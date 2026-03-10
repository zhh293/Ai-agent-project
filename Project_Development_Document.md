# Intelligent Agent Backend - Project Development Documentation

## 1. Project Overview
This project is a Java Spring Boot implementation of the `open-yachiyo` intelligent agent runtime. It replicates the functionality, architecture, and design patterns of the original Node.js application using the Spring ecosystem, specifically **Spring AI**.

The system serves as a backend for a desktop Live2D agent, handling:
-   **LLM Interaction**: Managing conversation loops, context, and prompts.
-   **Tool Execution**: Providing filesystem, shell, and custom capability access to the AI.
-   **Memory Management**: Long-term and short-term conversation memory.
-   **Persona Management**: Configurable agent personalities.
-   **Event System**: Real-time event broadcasting for UI and debugging.
-   **API Gateway**: HTTP and WebSocket interfaces for clients.

## 2. Technology Stack
-   **Language**: Java 17+
-   **Framework**: Spring Boot 3.2+
-   **AI Framework**: Spring AI (1.1.0 or latest snapshot)
-   **Build Tool**: Maven
-   **JSON Processing**: Jackson
-   **Utils**: Lombok, Hutool (optional for file/string utils)
-   **Web**: Spring WebMVC, Spring WebSocket

## 3. Architecture & Design Patterns

### 3.1 Layered Architecture
The project follows a standard Spring Layered Architecture but adapts specific patterns from the original Node.js project:

1.  **Interface Layer (`controller`)**: REST APIs and WebSocket endpoints mimicking `gateway/server.js`.
2.  **Service Layer (`service`)**: Core business logic.
    -   `AgentLoopService`: Corresponds to `runtime/loop/toolLoopRunner.js`.
    -   `ToolExecutionService`: Corresponds to `runtime/executor/toolExecutor.js`.
    -   `MemoryService`: Corresponds to `runtime/session/`.
    -   `PersonaService`: Corresponds to `runtime/persona/`.
3.  **Component Layer (`component`)**:
    -   `EventBus`: A singleton event manager (Observer Pattern) mimicking `runtime/bus/eventBus.js`.
    -   `ToolRegistry`: Strategy Pattern for tool adapters.
4.  **Infrastructure Layer (`repository`, `client`)**:
    -   File-based storage for sessions/memory (to match `FileSessionStore`).
    -   LLM Client (OpenAI/Spring AI implementation).

### 3.2 Key Design Patterns
-   **Singleton**: For `EventBus`, `ToolRegistry`, `AgentManager`.
-   **Observer**: For the Event Bus system (`RuntimeEventBus`).
-   **Strategy**: For Tool Adapters (`fs`, `shell`, `memory`, `voice`).
-   **State Machine**: For the Agent Loop (Idle -> Thinking -> ToolExecution -> Response).
-   **Template Method**: For tool execution pipelines (Policy check -> Execution -> Logging).

## 4. Project Structure
```text
src/main/java/com/example/agent
├── AgentApplication.java
├── config/
│   ├── AppConfig.java
│   ├── AiConfig.java         # Spring AI ChatClient configuration
│   ├── WebSocketConfig.java  # WebSocket setup
│   └── WebConfig.java        # CORS and static resources
├── common/
│   ├── event/                # Event Bus system
│   │   ├── EventBus.java
│   │   └── AgentEvent.java
│   ├── exception/
│   └── utils/
├── model/
│   ├── session/              # Session, Message, MemoryEntry
│   ├── persona/              # PersonaProfile, PersonaConfig
│   └── tool/                 # ToolDefinition, ToolExecutionResult
├── service/
│   ├── AgentLoopService.java # Main AI Loop logic
│   ├── LlmService.java       # Wrapper around Spring AI ChatClient
│   ├── MemoryService.java    # Long-term/Short-term memory
│   ├── PersonaService.java   # Persona loading and prompt building
│   └── ToolService.java      # Tool registration and execution
├── tools/                    # Tool Implementations
│   ├── adapters/
│   │   ├── FileSystemAdapter.java
│   │   ├── ShellAdapter.java
│   │   └── VoiceAdapter.java
│   └── ToolRegistry.java
└── controller/
    ├── AgentController.java  # HTTP Endpoints
    └── AgentWebSocketHandler.java # Real-time communication
```

## 5. Detailed Implementation Requirements

### 5.1 Event Bus (`RuntimeEventBus`)
**Requirement**: Replicate `runtime/bus/eventBus.js`.
-   Must support topic-based publishing and subscribing.
-   Topics: `ui.*`, `client.*`, `voice.*`, `debug.*`.
-   Must support a wildcard `*` or `__bus_all__` for debug streams.
-   **Implementation**: Use Spring's `ApplicationEventPublisher` or a custom `Flux`-based implementation if high-throughput streaming is needed. For simplicity, a wrapper around `ApplicationEventPublisher` is recommended, or a custom `Map<String, List<Consumer<Event>>>`.

### 5.2 Tool System (`ToolRegistry` & `ToolExecutor`)
**Requirement**: Replicate `runtime/tooling/`.
-   **Registry**: Load tools from configuration.
-   **Adapters**:
    -   `fs`: Read/Write files, List directories (Security: restrict to workspace).
    -   `shell`: Execute commands (Security: requires approval or whitelist).
    -   `voice`: TTS integration (call external API).
-   **Spring AI Integration**: Register tools as `java.util.function.Function` beans or use `FunctionCallback`.
-   **Middleware**: Implement "side-effect" checks (Read vs Write) and Policy enforcement (e.g., asking user permission for Shell commands).

### 5.3 Agent Loop (`ToolLoopRunner`)
**Requirement**: Replicate `runtime/loop/toolLoopRunner.js`.
-   **Logic**:
    1.  Receive User Input.
    2.  Build Context:
        -   Load Persona (System Prompt).
        -   Load Recent Messages (Short-term memory).
        -   Retrieve Relevant Long-term Memory (RAG/Vector search or Keyword search).
    3.  Call LLM.
    4.  **Loop**:
        -   If LLM requests Tool Execution -> Execute Tool -> Append Result to History -> Call LLM again.
        -   If LLM generates Text -> Stream to User -> End Turn.
    5.  Update Memory (Append new messages).

### 5.4 Memory System (`SessionStore`)
**Requirement**: Replicate `runtime/session/`.
-   **Storage**: File-based JSON storage (to match original).
-   **Structure**:
    -   `sessions/{sessionId}.json`: Chat history.
    -   `memory/{sessionId}-ltm.json`: Long-term memory summaries/entries.
-   **Functionality**:
    -   `buildContext()`: Select last N messages.
    -   `summarize()`: Periodically compress old messages into summaries.

### 5.5 Persona Management
**Requirement**: Replicate `runtime/persona/`.
-   Load personas from YAML/JSON files.
-   Attributes: `name`, `description`, `system_prompt`, `voice_config`.
-   Allow dynamic switching of personas.

### 5.6 API Gateway
**Requirement**: Replicate `gateway/server.js`.
-   **HTTP**:
    -   `POST /api/chat`: Send message.
    -   `GET /api/history`: Get chat history.
    -   `GET /api/config`: Get system config.
-   **WebSocket**:
    -   Path: `/ws`
    -   Protocol: JSON-RPC or Event-based (match original).
    -   Push `assistant.message`, `tool.execution`, `agent.state` events to client.

## 6. Development Steps

### Step 1: Project Initialization
1.  Create Spring Boot project with dependencies: `spring-boot-starter-web`, `spring-boot-starter-websocket`, `spring-ai-openai-spring-boot-starter` (or other provider), `lombok`.
2.  Configure `application.yml` with OpenAI API keys and Workspace paths.

### Step 2: Core Infrastructure
1.  Implement `EventBus`.
2.  Implement `FileSessionStore` (JSON Read/Write).
3.  Implement `ToolRegistry` structure.

### Step 3: Tool Implementation
1.  Create `FileSystemTool` (using `java.nio`).
2.  Create `ShellTool` (using `ProcessBuilder`).
3.  Register them as Spring Beans implementing `Function<Request, Response>`.

### Step 4: Agent Logic
1.  Implement `PersonaService` to load system prompts.
2.  Implement `AgentLoopService`. Use `ChatClient` from Spring AI.
3.  Handle the "Tool Call Loop" manually if strictly replicating `ToolLoopRunner`, or use Spring AI's auto-tool-calling if behavior matches. *Recommendation: Manual loop allows better control over events and state updates which is required for the UI feedback.*

### Step 5: API & WebSocket
1.  Create `AgentController`.
2.  Setup WebSocket handlers to stream LLM tokens and Tool events to the frontend.

### Step 6: Testing & Verification
1.  Verify Tool Execution (File creation, Command run).
2.  Verify Context/Memory retention across restarts.
3.  Connect to existing Electron Frontend (if available) or test with Postman/cURL.

## 7. Configuration Reference (application.yml)
```yaml
server:
  port: 3000 # Match original gateway port

spring:
  application:
    name: intelligent-agent-backend
  ai:
    openai:
      api-key: ${OPENAI_API_KEY}
      chat:
        options:
          model: gpt-4-turbo

agent:
  workspace: "./workspace"
  tools:
    fs:
      enabled: true
      root: "./workspace/files"
    shell:
      enabled: false # Default off for safety
  memory:
    max-context-messages: 20
```

## 8. Dependencies (pom.xml snippet)
```xml
<dependencies>
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-websocket</artifactId>
    </dependency>
    <dependency>
        <groupId>org.springframework.ai</groupId>
        <artifactId>spring-ai-openai-spring-boot-starter</artifactId>
        <version>0.8.1</version> <!-- Check for latest -->
    </dependency>
    <dependency>
        <groupId>org.projectlombok</groupId>
        <artifactId>lombok</artifactId>
        <optional>true</optional>
    </dependency>
    <dependency>
        <groupId>com.fasterxml.jackson.core</groupId>
        <artifactId>jackson-databind</artifactId>
    </dependency>
</dependencies>
```
