# yu-ai-agent 接口文档

本文档详细描述了 `yu-ai-agent` 项目提供的 RESTful API 接口。

## 基础信息
- **Base URL**: `/ai`
- **Host**: `localhost:8080` (默认)
- **Content-Type**: `application/json` (部分接口除外)

---

## 1. 恋爱大师应用 (Love App)

提供与“恋爱大师”AI 角色进行交互的接口，支持多种响应模式。

### 1.1 同步对话
发送消息并等待 AI 完成完整回复后返回。

- **URL**: `/ai/love_app/chat/sync`
- **Method**: `GET`
- **Description**: 适用于短回复或不需要实时反馈的场景。

**请求参数 (Query Params)**:
| 参数名 | 类型 | 必填 | 描述 | 示例 |
| :--- | :--- | :--- | :--- | :--- |
| `message` | string | 是 | 用户发送的消息内容 | "我刚分手，很难过怎么办？" |
| `chatId` | string | 是 | 会话 ID，用于维持上下文记忆 | "user_123" |

**响应示例**:
```text
分手确实是一件痛苦的事情，但也是重新认识自己的机会...（完整回复内容）
```

---

### 1.2 SSE 流式对话 (Flux<String>)
使用 Server-Sent Events (SSE) 技术，实时推送 AI 的生成内容（纯文本流）。

- **URL**: `/ai/love_app/chat/sse`
- **Method**: `GET`
- **Produces**: `text/event-stream`
- **Description**: 适用于前端需要打字机效果展示的场景。

**请求参数**:
| 参数名 | 类型 | 必填 | 描述 |
| :--- | :--- | :--- | :--- |
| `message` | string | 是 | 用户发送的消息内容 |
| `chatId` | string | 是 | 会话 ID |

**响应数据**:
返回一系列文本片段 (Chunk)，客户端需拼接展示。

---

### 1.3 SSE 流式对话 (ServerSentEvent)
返回封装好的 `ServerSentEvent` 对象流。

- **URL**: `/ai/love_app/chat/server_sent_event`
- **Method**: `GET`
- **Produces**: `text/event-stream`
- **Description**: 相比纯文本流，提供了更标准的 SSE 格式封装。

**请求参数**:
同上。

**响应结构**:
```json
data: "分手"
data: "确实"
data: "是"
...
```

---

### 1.4 SSE 流式对话 (SseEmitter)
使用 Spring MVC 的 `SseEmitter` 进行流式推送。

- **URL**: `/ai/love_app/chat/sse_emitter`
- **Method**: `GET`
- **Produces**: `text/event-stream`
- **Description**: 设置了 3 分钟 (180000ms) 的超时时间，适合生成时间较长的长文本回复。

**请求参数**:
同上。

**技术细节**:
- 超时时间: 180s
- 异常处理: 发生 IO 异常时会调用 `completeWithError`。

---

## 2. Manus 超级智能体 (YuManus)

提供与具备自主规划能力的 YuManus 智能体交互的接口。

### 2.1 流式任务执行
启动 YuManus 智能体处理复杂任务。

- **URL**: `/ai/manus/chat`
- **Method**: `GET`
- **Produces**: `text/event-stream`
- **Description**: 智能体会根据输入自动规划步骤、调用工具（如搜索、文件操作），并实时流式返回执行过程和结果。

**请求参数**:
| 参数名 | 类型 | 必填 | 描述 | 示例 |
| :--- | :--- | :--- | :--- | :--- |
| `message` | string | 是 | 用户的复杂任务指令 | "帮我搜索一下 Spring AI 的最新版本，并整理成一份简报保存到本地文件" |

**响应数据**:
流式返回智能体的思考过程、工具调用结果以及最终回答。

---

## 3. 数据模型

### 3.1 LoveReport (恋爱报告)
虽然主要通过 API 返回文本，但在 `LoveApp` 内部逻辑中支持生成结构化报告（代码中对应 `doChatWithReport` 方法，目前未直接暴露为独立 HTTP 接口，但可作为未来扩展参考）。

```java
{
  "title": "String - 报告标题",
  "suggestions": ["String - 建议1", "String - 建议2", ...]
}
```

## 4. 错误码与异常
- **500 Internal Server Error**: 通常由于 AI 服务调用失败、网络超时或工具执行异常（如文件读写权限不足）引起。
