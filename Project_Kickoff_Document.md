# Intelligent Agent Backend - 项目重构与技术实现文档 (Open-Yachiyo Port)

## 1. 项目愿景与功能目标
本项目旨在基于 Python 生态，完整复刻 `open-yachiyo` (Node.js) 智能体运行时的核心能力。目标是构建一个支持多模态输入（初期为文本）、具备 ReAct 推理能力、支持 Human-in-the-loop (人工介入审核) 的智能体后端系统。

### 1.1 核心功能效果
1.  **全双工流式交互**: 用户在前端发送指令，后端通过 Server-Sent Events (SSE) 实时推送 AI 的思考状态、工具调用请求、执行结果及最终回复。
2.  **ReAct 智能循环 (Reasoning + Acting)**:
    -   AI 模型根据输入判断是输出文本还是调用工具。
    -   **文本输出**: 直接流式推送到前端并**结束当前轮次**。
    -   **工具调用**: 解析参数 -> 触发事件 -> (必选)人工审核 -> 执行工具 -> 结果回填 -> **递归再次调用 AI**。
    -   **最大尝试次数 (Max Steps)**: 为防止无限循环，需设置最大递归次数（如 10 次），超过次数若未输出文本则强制终止并报错。
    -   AI 思考的状态和目前的输出都要推送到前端，方便 Debug。
3.  **Human-in-the-loop (人机回环)**:                                                                                                                                                                                                                                                                                                                                                                                                                          
    -   对敏感工具（如 Shell 命令、浏览器自动化）实施自动拦截。
    -   **挂起 (Suspend)**: 系统暂停执行，保持上下文，向前端发送审核请求。
    -   **恢复 (Resume)**: 用户确认/拒绝后，系统恢复上下文继续执行。
4.  **纯文件系统存储**: 摒弃数据库，采用 JSON 文件直接存储会话历史与记忆，实现零依赖部署。
5.  **记忆增强**:
    -   **短期记忆**: 基于滑动窗口 (Sliding Window) 截取最近对话。
    -   **长期记忆**: 基于**摘要 + 检索 (Summary + Retrieval)** 的归档与召回机制。
6.  **全能浏览器交互**: 深度集成 Playwright 引擎，支持页面导航、元素点击、键盘输入、滚动和截图分析。当 Agent 遇到阻碍（如遇到验证码、需要扫码登录时），会自动暂停并截取当前画面发送给用户，等待人类确认后继续执行。

## 2. 技术栈选型

| 模块 | 技术选型 | 说明 |
| :--- | :--- | :--- |
| **语言** | Python 3.11+ | 异步友好、生态丰富 |
| **核心框架** | FastAPI | Web API 与依赖注入 |
| **AI 框架** | LangChain | 统一 LLM 接口、消息协议、工具编排与 ReAct |
| **Web 通信** | Starlette SSE | 实现 `/api/chat` 流式接口，单向实时推送 |
| **异步处理** | asyncio | 使用 `asyncio.Queue` 实现事件总线 (`RuntimeEventBus`) |
| **数据存储** | json + 文件 I/O | JSON 序列化存储 Session 和 Memory，模拟 NoSQL |
| **配置与解析** | pydantic, PyYAML | 配置校验与 Persona 解析 |
| **浏览器自动化** | Playwright | 页面操作与截图分析 |

## 3. 详细功能实现思路

### 3.1 智能体核心循环 (Agent Loop)
**目标**: 实现 ReAct (Reasoning + Acting) 循环。
**实现类**: `agent_loop_service.py`

1.  **上下文初始化**:
    -   从 `persona_service` 加载 System Prompt (人设)。
    -   从 `memory_service` 加载最近 N 条历史消息 (Sliding Window)。
    -   注入长期记忆检索结果 (Relevant Past Memories)。
2.  **LLM 调用与事件流**:
    -   使用 LangChain 的 ChatModel 与消息协议发起请求。
    -   **流式模拟**: 捕获 token 输出，封装为 `llm.stream.delta` 事件通过 SSE 推送。
3.  **工具调用拦截**:
    -   LangChain Tools 自动识别工具调用。
    -   **关键**: 使用 `tool_registry` 对工具实现进行包装 (Wrapper)。
    -   在工具执行**前**，触发 `tool.call` 事件通知前端。
    -   在工具执行**后**，触发 `tool.result` 事件汇报结果。
4.  **递归逻辑**:
    -   如果 LLM 返回工具调用，执行工具后，将结果作为 `ToolResponseMessage` 添加到历史，**自动**或**手动**再次发起 LLM 请求，直到 LLM 输出最终文本。
    -   **终止条件**:
        -   LLM 输出纯文本内容。
        -   达到最大循环次数 (Max Steps)。
5.  **异常与降级**:
    -   单次工具调用失败时，记录错误并回填到历史，允许模型选择改用其他工具或改写策略。
    -   LLM 超时或网络异常时，按策略重试并保持事件流可见性。

### 3.2 敏感操作审核 (Human-in-the-loop)
**目标**: 在工具执行前暂停，等待用户确认。
**实现类**: `security_policy_service.py`, `approval_service.py`

1.  **策略检查**: 在工具 Wrapper 中，调用 `security_policy_service.is_tool_allowed`。
2.  **挂起流程**:
    -   如果工具被标记为 `NeedApproval` (如 `shell_exec`、`browser_action`)。
    -   生成全局唯一的 `approval_id`。
    -   抛出自定义异常 `ApprovalRequiredException`，**打断**当前同步执行路径。
    -   `agent_loop_service` 捕获异常，将当前上下文 (`AgentLoopContext`) 存入内存 Map (`suspended_contexts`)。
    -   推送 `agent.state = suspended` 和 `tool.approval_required` 事件。
3.  **恢复流程**:
    -   前端调用 POST `/api/confirm?approvalId=xxx&confirmed=true`。
    -   后端根据 `approval_id` 找回 Session ID 和上下文。
    -   在历史记录中插入系统消息 "User approved..."。
    -   **重新激活** Agent Loop，AI 将看到用户的批准并继续尝试执行。
4.  **一致性保证**:
    -   挂起上下文持久化到文件，避免服务重启导致审批丢失。
    -   审批恢复时校验 session 与 approval 的映射关系。

### 3.3 存储与记忆 (Memory System)
**目标**: 文件级持久化，不依赖数据库。
**实现类**: `memory_service.py`, `long_term_memory_service.py`

1.  **Session 存储**:
    -   路径: `workspace/sessions/{session_id}.json` (参考 `~/yachiyo/data/session-store/sessions/`)
    -   格式: JSON 对象，包含全量历史记录。
    -   **数据结构**:
        ```json
        {
          "session_id": "uuid",
          "messages": [ ...全量历史记录... ],
          "memory": { ...长期记忆索引... },
          "settings": { ...权限配置... }
        }
        ```
    -   读写: 使用 `json` 直接读写文件。
    -   写入: 使用临时文件 + 原子替换，避免中途写失败造成损坏。
    -   并发: 对同一 session 文件加文件锁，防止并行写入冲突。
2.  **上下文构建 (Context Builder)**:
    -   **滑动窗口 (Sliding Window)**:
        -   倒序遍历 `messages`。
        -   **条数限制**: 最多 `max_messages` (默认 12 条)。
        -   **字数限制**: 总字符数不超过 `max_chars` (默认 12,000 字符)。
    -   结果: 生成精简的 `List[Message]` 发送给 LLM。
3.  **长期记忆 (Summary + Retrieval)**:
    -   **归档 (Archive)**: 那些滑出窗口的、很久之前的消息，会被“归档”。
    -   **摘要 (Summary)**: 对归档消息生成摘要文本。
    -   **检索 (Retrieval)**: 当用户发新消息时，系统使用新消息的关键词 (Tokenizer) 去匹配归档消息中的条目。
    -   **注入 (Injection)**: 匹配到的历史片段作为 System Prompt 的一部分 ("Relevant past memories: ...") 注入给 AI。

### 3.4 前后端通信协议 (Event Protocol)
**目标**: 保持与 Node.js 版前端的兼容性。
**实现类**: `runtime_event_bus.py`, `agent_manager.py`

-   **通道**: SSE (Server-Sent Events)
-   **事件类型**:
    -   `loop.start`: 循环开始
    -   `agent.state`: `thinking` | `idle` | `suspended`
    -   `llm.stream.delta`: 文本流增量
    -   `tool.call`: 工具调用详情 (name, args)
    -   `tool.result`: 工具执行结果
    -   `tool.approval_required`: 审核请求
-   **隔离机制**: `agent_manager` 在订阅 EventBus 时，必须根据 `session_id` 进行过滤，防止多用户消息串扰。
-   **稳定性**: 添加心跳事件，保证长连接在空闲期不被中间层断开。

### 3.5 全能浏览器交互 (Browser Automation)
**目标**: 提供强健的页面操作能力，并与人机回环机制无缝联动。
**实现类**: `browser_service.py`, `tools/browser_actions.py`

1.  **能力范围**:
    -   页面导航、元素点击、键盘输入、滚动。
    -   截图采集与图像信息回传。
2.  **阻碍检测与挂起**:
    -   识别验证码、扫码登录等阻碍场景。
    -   自动触发挂起流程，截图并通过事件流回传。
    -   由用户确认后继续执行或取消当前任务。
3.  **与 ReAct 循环的衔接**:
    -   浏览器动作以工具调用的形式被模型触发。
    -   工具执行结果（含截图路径或摘要）回填到历史，供模型继续推理。
4.  **资源与隔离**:
    -   每个 session 使用独立的浏览器上下文，避免状态互相污染。
    -   任务结束后及时释放页面与上下文，控制资源占用。

## 4. 项目结构概览
```text
app/
├── common/
│   ├── event/            # 事件总线 (asyncio)
│   └── exception/        # 审批异常定义
├── controllers/          # Web 接口
├── manager/              # 会话与SSE连接管理
├── services/             # 核心业务
│   ├── agent_loop_service.py      # ReAct 循环与挂起恢复
│   ├── approval_service.py        # 审批状态管理
│   ├── memory_service.py          # 会话文件存储 (Session Store)
│   ├── long_term_memory_service.py# 长期记忆 (Summary + Retrieval)
│   ├── persona_service.py         # 人设加载
│   ├── security_policy_service.py # 权限策略
│   └── browser_service.py         # 浏览器交互与截图
└── tools/                # 工具层
    ├── tool_registry.py           # 动态注册与拦截
    └── adapters/                  # 具体实现 (FS, Shell, Browser, Voice)
```

## 5. 当前进度与下一步计划
-   [x] **基础架构**: EventBus, AgentLoop, ToolRegistry 已完成。
-   [x] **核心循环**: ReAct 模式已跑通。
-   [x] **安全审核**: 挂起/恢复机制已实现。
-   [x] **文件存储**: JSON 读写已实现。
-   [ ] **待优化**:
    -   完善 `context_builder` 的滑动窗口算法细节 (max_messages=12, max_chars=12000)。
    -   实现长期记忆的**摘要与检索**逻辑。
    -   对接真实的 LLM API (目前需配置 Key)。
    -   实现真实的 TTS 调用 (目前为 Mock)。
    -   完善 Playwright 的阻碍检测与截图回传策略。

---
**注**: 本文档严格依照 `open-yachiyo` (Node.js) 的核心架构与功能描述生成，确保 Python 重构版在功能与行为上的一致性。
