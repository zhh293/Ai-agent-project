package com.example.agent.service;

import com.example.agent.common.event.RuntimeEventBus;
import com.example.agent.common.exception.ApprovalRequiredException;
import com.example.agent.tools.ToolRegistry;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.ChatClient;
import org.springframework.ai.chat.ChatResponse;
import org.springframework.ai.chat.messages.*;
import org.springframework.ai.chat.prompt.Prompt;
import org.springframework.ai.model.function.FunctionCallback;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Flux;

import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;

@Slf4j
@Service
@RequiredArgsConstructor
public class AgentLoopService {

    private final RuntimeEventBus eventBus;
    private final ChatClient chatClient;
    private final ToolRegistry toolRegistry;
    private final MemoryService memoryService;
    private final PersonaService personaService;
    private final ApprovalService approvalService;

    private final Map<String, AgentLoopContext> suspendedContexts = new ConcurrentHashMap<>();
    private final int MAX_STEPS = 10;

    public void runLoop(String sessionId, String userInput) {
        List<Message> history = memoryService.loadHistory(sessionId);
        if (history.isEmpty()) {
            String systemPrompt = personaService.buildSystemPrompt();
            history.add(new SystemMessage(systemPrompt));
        }

        history.add(new UserMessage(userInput));
        memoryService.saveHistory(sessionId, history);

        String traceId = UUID.randomUUID().toString();
        AtomicLong eventSeq = new AtomicLong(0);

        AgentLoopContext context = AgentLoopContext.builder()
                .sessionId(sessionId)
                .traceId(traceId)
                .eventSeq(eventSeq)
                .stepIndex(0)
                .eventBus(eventBus)
                .history(history)
                .permissionLevel(SecurityPolicyService.PermissionLevel.HIGH)
                .build();

        context.emit("loop.start", Map.of("input_chars", userInput.length()));
        context.emit("agent.state", "thinking");

        executeStep(context, history, 0);
    }

    public void resumeLoop(String approvalId, boolean approved) {
        ApprovalService.PendingApproval approval = approvalService.getApproval(approvalId);
        if (approval == null) {
            log.warn("Approval not found: {}", approvalId);
            return;
        }

        String sessionId = approval.getSessionId();
        AgentLoopContext context = suspendedContexts.remove(sessionId);
        if (context == null) {
            log.error("No suspended context found for session {}", sessionId);
            return;
        }

        AgentLoopContext.set(context);

        try {
            if (approved) {
                context.emit("agent.state", "thinking");

                toolRegistry.executeApprovedTool(approvalId, context);
                approvalService.resolveApproval(approvalId, true);
                executeStep(context, context.getHistory(), context.getStepIndex() + 1);
            } else {
                approvalService.resolveApproval(approvalId, false);
                context.getHistory().add(new SystemMessage("User denied the tool execution."));

                context.emit("agent.state", "thinking");
                executeStep(context, context.getHistory(), context.getStepIndex() + 1);
            }
        } catch (Exception e) {
            log.error("Error resuming loop", e);
            context.emit("error", Map.of("message", e.getMessage()));
            context.emit("agent.state", "idle");
        } finally {
            AgentLoopContext.clear();
        }
    }

    private void executeStep(AgentLoopContext context, List<Message> history, int stepIndex) {
        if (stepIndex >= MAX_STEPS) {
            context.emit("error", Map.of("message", "Max steps reached"));
            context.emit("agent.state", "idle");
            memoryService.saveHistory(context.getSessionId(), history);
            return;
        }

        context.setStepIndex(stepIndex);
        context.setStartHistoryIndex(history.size());
        AgentLoopContext.set(context);

        Prompt prompt = new Prompt(history);

        Flux<ChatResponse> flux = chatClient.prompt(prompt)
                .functions(toolRegistry.getFunctionCallbacks(context).toArray(new FunctionCallback[0]))
                .stream()
                .chatResponse();

        StringBuilder contentBuilder = new StringBuilder();
        flux.subscribe(
                response -> {
                    if (response.getResult() == null || response.getResult().getOutput() == null) {
                        return;
                    }
                    String delta = response.getResult().getOutput().getContent();
                    if (delta == null || delta.isEmpty()) {
                        return;
                    }
                    contentBuilder.append(delta);
                    context.emit("llm.stream.delta", Map.of("delta", delta));
                },
                e -> {
                    Throwable cause = e;
                    while (cause != null && !(cause instanceof ApprovalRequiredException)) {
                        cause = cause.getCause();
                    }

                    if (cause instanceof ApprovalRequiredException are) {
                        log.info("Loop suspended for approval: {}", are.getApprovalId());
                        suspendedContexts.put(context.getSessionId(), context);
                        memoryService.saveHistory(context.getSessionId(), history);
                        context.emit("agent.state", "suspended");
                        return;
                    }

                    log.error("Loop error", e);
                    context.emit("error", Map.of("message", e.getMessage()));
                    context.emit("agent.state", "idle");
                    memoryService.saveHistory(context.getSessionId(), history);
                },
                () -> {
                    int start = Math.min(Math.max(context.getStartHistoryIndex(), 0), history.size());
                    List<Message> delta = history.subList(start, history.size());
                    boolean hasToolResult = delta.stream().anyMatch(m -> m instanceof ToolResponseMessage);
                    boolean hasToolCall = delta.stream().anyMatch(m -> (m instanceof AssistantMessage am)
                            && am.getToolCalls() != null && !am.getToolCalls().isEmpty());
                    boolean hasText = contentBuilder.length() > 0;

                    if (hasToolResult) {
                        memoryService.saveHistory(context.getSessionId(), history);
                        executeStep(context, history, stepIndex + 1);
                        return;
                    }

                    if (hasText) {
                        String fullContent = contentBuilder.toString();
                        history.add(new AssistantMessage(fullContent));
                        context.emit("llm.final", Map.of("decision", Map.of("type", "final", "output", fullContent)));
                        context.emit("agent.state", "idle");
                        memoryService.saveHistory(context.getSessionId(), history);
                        return;
                    }

                    if (hasToolCall) {
                        context.emit("agent.state", "idle");
                        memoryService.saveHistory(context.getSessionId(), history);
                        return;
                    }

                    context.emit("agent.state", "idle");
                    memoryService.saveHistory(context.getSessionId(), history);
                });
    }
}
