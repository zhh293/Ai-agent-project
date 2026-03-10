# Intelligent Agent Backend - 项目实现报告

## 1. 项目概述
本项目是 `open-yachiyo` 智能体运行时的 Java Spring Boot 复刻版。旨在提供一个功能完整、架构一致的后端服务，支持 ReAct 思考循环、工具调用、长期记忆、安全策略及实时事件流。

## 2. 技术栈与设计模式

### 2.1 核心技术栈
-   **语言**: Java 17
-   **框架**: Spring Boot 3.2.5
-   **AI 框架**: Spring AI 1.0.0+ (集成 OpenAI/兼容模型)
-   **Web**: Spring WebMVC (REST API), Spring SSE (Server-Sent Events)
-   **数据存储**: 文件系统 (JSON/YAML) + 内存缓存 (ConcurrentHashMap)
-   **工具库**: Lombok, Jackson, Reactor Core

### 2.2 核心设计模式
-   **Observer (观察者模式)**: `RuntimeEventBus` 实现了事件发布/订阅机制，用于组件间解耦和前端实时通信。
-   **Strategy (策略模式)**: `ToolRegistry` 管理不同工具的实现策略；`SecurityPolicyService` 根据不同权限等级应用不同的安全策略。
-   **Template Method (模板方法)**: 工具执行流程（权限检查 -> 审批 -> 执行 -> 日志/事件）被封装在通用模板中。
-   **State Machine (状态机)**: Agent 的思考循环（Idle -> Thinking -> Tool Execution -> Suspended -> Resumed）本质上是一个状态机管理。
-   **Proxy/Decorator (代理/装饰器模式)**: `ToolRegistry` 对原始工具函数进行包装，透明地注入了上下文获取、事件发射和权限检查逻辑。
-   **ThreadLocal Context**: 使用 `AgentLoopContext` 在同一线程的调用链中传递会话信息 (SessionID, TraceID)。

## 3. 功能实现详情

### 3.1 智能体核心循环 (Agent Loop)
-   **实现类**: [AgentLoopService.java](src/main/java/com/example/agent/service/AgentLoopService.java)
-   **技术/方法**: Spring AI `ChatClient`, ReAct Pattern, ThreadLocal
-   **完成功能**:
    -   **ReAct 思考循环**: 实现了 "Prompt -> LLM -> Tool Call -> Observation -> Prompt" 的递归循环，最大步数限制为 10。
    -   **上下文管理**: 自动加载 Persona System Prompt 和用户历史消息。
    -   **流式模拟**: 模拟了 LLM 的流式输出事件 (`llm.stream.delta`)。
    -   **挂起与恢复 (Suspend/Resume)**: 支持在遇到 `ApprovalRequiredException` 时中断循环，保存上下文，并在用户批准后恢复执行。

### 3.2 工具系统与安全 (Tooling & Security)
-   **实现类**: [ToolRegistry.java](src/main/java/com/example/agent/tools/ToolRegistry.java), [SecurityPolicyService.java](src/main/java/com/example/agent/service/SecurityPolicyService.java)
-   **技术/方法**: Java Functional Interface, Reflection, Exception Handling
-   **完成功能**:
    -   **动态注册**: 支持运行时注册工具函数。
    -   **AOP 式拦截**: 在工具执行前自动进行 `SecurityPolicyService.isToolAllowed` 检查。
    -   **Human-in-the-loop (人机回环)**: 对高危工具（如 `shell_exec`）强制抛出审批异常，触发前端确认流程。
    -   **工具适配器**:
        -   **FileSystem**: [FileSystemAdapter.java](src/main/java/com/example/agent/tools/adapters/FileSystemAdapter.java) - 实现文件读写与列表。
        -   **Shell**: [ShellAdapter.java](src/main/java/com/example/agent/tools/adapters/ShellAdapter.java) - 实现命令执行，内置白名单命令审计。
        -   **Voice**: [VoiceAdapter.java](src/main/java/com/example/agent/tools/adapters/VoiceAdapter.java) - 实现 TTS 接口与事件。

### 3.3 事件总线 (Event Bus)
-   **实现类**: [RuntimeEventBus.java](src/main/java/com/example/agent/common/event/RuntimeEventBus.java)
-   **技术/方法**: Reactor `Sinks.Many` (Flux), SSE
-   **完成功能**:
    -   **全双工事件流**: 支持后端组件向特定 Topic 发布事件。
    -   **前端同步**: 通过 `/api/chat` 的 SSE 接口，将 `runtime.event` 实时推送到前端，确保 UI 状态（思考中、工具调用卡片、审批弹窗）与后端完全同步。
    -   **标准协议**: 严格复刻 `open-yachiyo` 的 `RuntimeEventPayload` 格式。

### 3.4 记忆与人格 (Memory & Persona)
-   **实现类**: [MemoryService.java](src/main/java/com/example/agent/service/MemoryService.java), [PersonaService.java](src/main/java/com/example/agent/service/PersonaService.java), [LongTermMemoryService.java](src/main/java/com/example/agent/service/LongTermMemoryService.java)
-   **技术/方法**: JSON Serialization (Jackson), File I/O
-   **完成功能**:
    -   **人格加载**: 从 `workspace/persona/` 加载 `SOUL.md`, `profile.yaml` 等文件构建 System Prompt。
    -   **会话持久化**: 将短期对话历史保存为 JSON 文件。
    -   **长期记忆**: 实现了基于 JSON 的简易向量库（模拟），支持 `memory_write` 和 `memory_search` 工具，允许 Agent 自主存取知识。

## 4. 目录结构说明
```text
src/main/java/com/example/agent
├── common/
│   ├── event/            # 事件总线与Payload定义
│   └── exception/        # 自定义异常 (如 ApprovalRequiredException)
├── controller/           # Web API (Chat, Confirm)
├── manager/              # 会话管理与SSE连接维护
├── service/              # 核心业务逻辑 (Loop, Memory, Persona, Security)
└── tools/                # 工具定义与适配器
    └── adapters/         # 具体工具实现 (FS, Shell, Voice)
```
