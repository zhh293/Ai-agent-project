# Intelligent Agent Frontend - 项目技术与实现文档

## 1. 项目愿景与功能目标
本项目前端旨在与智能体后端配套，提供可视化的对话、工具调用、审批与浏览器交互体验。重点是稳定的流式交互、清晰的状态可视化与人机协同操作。

### 1.1 核心功能效果
1.  **流式对话体验**: 接收后端 SSE 事件，实时渲染 AI 输出、工具调用、执行结果与最终回复。
2.  **ReAct 过程可视化**:
    -   展示 `agent.state`、`llm.stream.delta`、`tool.call`、`tool.result` 事件流。
    -   支持调试视图查看每个事件的原始数据。
3.  **Human-in-the-loop 审批**:
    -   收到 `tool.approval_required` 时弹出确认面板。
    -   用户确认/拒绝后通过 `/api/confirm` 反馈结果。
4.  **会话管理**:
    -   支持创建新会话、切换会话、展示会话历史。
    -   维护 `session_id` 并用于后续 SSE 订阅与请求。
5.  **浏览器操作呈现**:
    -   显示浏览器步骤与状态（如导航、点击、输入）。
    -   当后端回传截图路径时展示图片预览。
6.  **错误与异常提示**:
    -   对 SSE 断连、请求失败、工具执行异常给出明确提示。

## 2. 技术栈选型

| 模块 | 技术选型 | 说明 |
| :--- | :--- | :--- |
| **语言** | TypeScript | 类型安全与可维护性 |
| **框架** | React 18 | 组件化与生态成熟 |
| **构建** | Vite | 快速开发与打包 |
| **路由** | React Router | 会话页与设置页路由 |
| **状态管理** | Zustand | 轻量状态管理 |
| **样式** | Tailwind CSS | 组件级样式与主题 |
| **请求与流式** | Fetch + EventSource | POST 与 SSE 接入 |

## 3. 详细功能实现思路

### 3.1 SSE 流式通信
**目标**: 与后端 `/api/chat` 建立 SSE 通道，实时接收事件。
**实现模块**: `services/sse_client.ts`

1.  **发起会话请求**:
    -   POST `/api/chat` 携带 `session_id` 与 `message`。
    -   使用 `EventSource` 订阅响应流。
2.  **事件分发**:
    -   将 `llm.stream.delta` 拼接为可渲染消息。
    -   将 `tool.call` 与 `tool.result` 写入事件时间线。
    -   收到 `loop.end` 结束本次流。
3.  **心跳处理**:
    -   处理 `ping` 事件避免连接被中断。
    -   断线时自动提示并允许用户重连。

### 3.2 事件与消息模型
**目标**: 统一事件结构，便于组件消费。
**实现模块**: `types/event.ts`, `stores/chat_store.ts`

1.  **事件模型**:
    -   标准字段：`event`, `data`, `timestamp`。
2.  **消息模型**:
    -   `assistant`、`user`、`tool` 三类消息统一渲染。
3.  **事件时间线**:
    -   以 session 为维度存储事件列表与当前状态。

### 3.3 人机审批流程
**目标**: 当收到 `tool.approval_required` 时弹出审批。
**实现模块**: `components/ApprovalModal.tsx`

1.  **弹窗触发**:
    -   监听 `tool.approval_required` 事件。
    -   渲染工具名称与参数。
2.  **确认/拒绝**:
    -   POST `/api/confirm` 提交 `approval_id` 与 `confirmed`。
    -   提交后更新 UI 状态并继续事件监听。

### 3.4 会话管理
**目标**: 管理多会话与历史。
**实现模块**: `stores/session_store.ts`

1.  **创建会话**:
    -   用户首次发送消息时创建 `session_id`。
2.  **切换会话**:
    -   切换后加载会话历史与事件列表。
3.  **持久化**:
    -   在浏览器 localStorage 中保存 `session_id` 与会话列表。

### 3.5 浏览器交互呈现
**目标**: 呈现浏览器动作与截图。
**实现模块**: `components/BrowserPanel.tsx`

1.  **动作展示**:
    -   渲染 `browser_action` 的动作类型与目标信息。
2.  **截图预览**:
    -   收到 `screenshot_path` 后展示图片。

### 3.6 页面风格与类型
**目标**: 形成专业且辨识度高的智能体控制台视觉体系。

1.  **整体风格**:
    -   方向: 工业控制台 + 编辑部排版的混合风格，强调信息密度与指令感。
    -   基调: 深色背景、暖灰层级、冷色高亮，强调状态与动作。
2.  **色彩体系**:
    -   背景: 深石墨灰作为主底，区分面板层级。
    -   强调色: 冷青与琥珀用于高亮事件与审批按钮。
    -   状态色: 成功绿、警告橙、错误红用于 `agent.state` 与工具结果。
3.  **字体与排版**:
    -   标题: 具有工业感的展示字体用于页面标题与关键指标。
    -   正文: 清晰易读的几何无衬线用于对话与事件流。
    -   排版策略: 左对齐为主，关键卡片用细边框与分组标题。
4.  **布局结构**:
    -   双列结构: 左侧对话主窗，右侧事件时间线与浏览器面板。
    -   顶部状态栏: 显示 session、连接状态、当前 agent.state。
    -   底部输入区: 固定输入框与快捷工具按钮。
5.  **组件风格**:
    -   ChatWindow: 气泡采用极简圆角矩形，assistant 与 user 颜色对比明显。
    -   EventTimeline: 时间线卡片按事件类型分层，动效以轻量渐入。
    -   ApprovalModal: 强对比焦点面板，危险操作用强调色边框。
    -   BrowserPanel: 以“操作步骤 + 截图卡片”排列，信息密度优先。
6.  **交互与动效**:
    -   SSE 文本流以逐字渐显或细微闪烁光标强化实时感。
    -   工具调用触发时高亮对应卡片，完成后颜色回落。
    -   异常状态用抖动或红色脉冲提示。

## 4. 项目结构概览
```text
src/
├── components/
│   ├── ChatWindow.tsx
│   ├── EventTimeline.tsx
│   ├── ApprovalModal.tsx
│   └── BrowserPanel.tsx
├── pages/
│   ├── ChatPage.tsx
│   └── SettingsPage.tsx
├── services/
│   └── sse_client.ts
├── stores/
│   ├── chat_store.ts
│   └── session_store.ts
├── types/
│   └── event.ts
├── styles/
│   └── globals.css
└── main.tsx
```

## 5. 当前进度与下一步计划
-   [ ] **初始化项目**: Vite + React + TS + Tailwind 配置。
-   [ ] **基础 UI**: ChatWindow + Timeline + ApprovalModal。
-   [ ] **SSE 接入**: 打通 `/api/chat` 事件流。
-   [ ] **会话管理**: session 列表与本地持久化。
-   [ ] **浏览器面板**: 截图与操作步骤展示。

---
**注**: 本文档以当前后端事件协议为准，确保前后端交互一致。
