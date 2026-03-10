package com.example.agent.tools;

import com.example.agent.common.exception.ApprovalRequiredException;
import com.example.agent.service.AgentLoopContext;
import com.example.agent.service.ApprovalService;
import com.example.agent.service.SecurityPolicyService;
import lombok.Data;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.model.function.FunctionCallback;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Function;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.ai.chat.messages.AssistantMessage;
import org.springframework.ai.chat.messages.ToolResponseMessage;

/**
 * Replicates runtime/tooling/toolRegistry.js
 * Manages available tools and their configurations.
 * Wraps tool execution to emit events.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class ToolRegistry {

    private final Map<String, ToolDefinition> tools = new ConcurrentHashMap<>();
    private final SecurityPolicyService securityPolicyService;
    private final ApprovalService approvalService;
    private final ObjectMapper objectMapper;

    public <I, O> void register(String name, String description, Function<I, O> function, Class<I> inputType) {
        tools.put(name, new ToolDefinition(name, description, function, inputType));
        log.info("Registered tool: {}", name);
    }

    public List<FunctionCallback> getFunctionCallbacks(AgentLoopContext context) {
        List<FunctionCallback> callbacks = new ArrayList<>();
        for (ToolDefinition def : tools.values()) {
            callbacks.add(createWrappedCallback(def, context));
        }
        return callbacks;
    }

    public Object executeApprovedTool(String approvalId, AgentLoopContext context) {
        ApprovalService.PendingApproval approval = approvalService.getApproval(approvalId);
        if (approval == null) {
            throw new RuntimeException("Approval not found: " + approvalId);
        }

        ToolDefinition def = tools.get(approval.getToolName());
        if (def == null) {
            throw new RuntimeException("Tool not found: " + approval.getToolName());
        }

        AgentLoopContext ctx = context;
        String callId = java.util.UUID.randomUUID().toString();

        // Try to reuse callId from last history message if it's a ToolCall
        if (ctx != null && ctx.getHistory() != null && !ctx.getHistory().isEmpty()) {
            org.springframework.ai.chat.messages.Message lastMsg = ctx.getHistory().get(ctx.getHistory().size() - 1);
            if (lastMsg instanceof AssistantMessage am && !am.getToolCalls().isEmpty()) {
                callId = am.getToolCalls().get(0).id();
            }
        }

        Function original = def.function;
        Object result = original.apply(approval.getArgs());

        if (ctx != null) {
            // Add Tool Result to History
            if (ctx.getHistory() != null) {
                try {
                    String resultStr = objectMapper.writeValueAsString(result);
                    ToolResponseMessage.ToolResponse toolResponse = new ToolResponseMessage.ToolResponse(callId,
                            def.name, resultStr);
                    ctx.getHistory().add(new ToolResponseMessage(List.of(toolResponse)));
                } catch (Exception e) {
                    log.error("Failed to serialize tool result", e);
                }
            }

            ctx.emit("tool.result", Map.of(
                    "name", def.name,
                    "result", result,
                    "call_id", callId));
        }
        return result;
    }

    private <I, O> FunctionCallback createWrappedCallback(ToolDefinition def, AgentLoopContext context) {
        Function<I, O> original = (Function<I, O>) def.function;

        Function<I, O> wrapped = input -> {
            AgentLoopContext ctx = context; // Use captured context
            String callId = java.util.UUID.randomUUID().toString();

            if (ctx != null) {
                // Add AssistantMessage (Tool Call) to history
                if (ctx.getHistory() != null) {
                    try {
                        String argsStr = objectMapper.writeValueAsString(input);
                        AssistantMessage.ToolCall toolCall = new AssistantMessage.ToolCall(callId, "function", def.name,
                                argsStr);
                        ctx.getHistory().add(new AssistantMessage("", Map.of(), List.of(toolCall)));
                    } catch (Exception e) {
                        log.error("Failed to serialize tool args", e);
                    }
                }

                // Check if tool needs approval (e.g. shell_exec)
                if (def.name.equals("shell_exec")) {
                    String approvalId = approvalService.createApproval(ctx.getSessionId(), def.name, input);

                    ctx.emit("tool.approval_required", Map.of(
                            "call_id", callId,
                            "tool_name", def.name,
                            "approval_id", approvalId,
                            "args", input));

                    throw new ApprovalRequiredException(approvalId);
                }

                boolean allowed = securityPolicyService.isToolAllowed(def.name, ctx.getPermissionLevel());
                if (!allowed) {
                    String errorMsg = "Tool execution denied by policy: " + def.name;
                    ctx.emit("tool.error", Map.of(
                            "name", def.name,
                            "error", errorMsg,
                            "call_id", callId));
                    throw new RuntimeException(errorMsg);
                }

                ctx.emit("tool.call", Map.of(
                        "name", def.name,
                        "args", input,
                        "call_id", callId));
            }

            O result = original.apply(input);

            if (ctx != null) {
                // Add Tool Result to History
                if (ctx.getHistory() != null) {
                    try {
                        String resultStr = objectMapper.writeValueAsString(result);
                        ToolResponseMessage.ToolResponse toolResponse = new ToolResponseMessage.ToolResponse(callId,
                                def.name, resultStr);
                        ctx.getHistory().add(new ToolResponseMessage(List.of(toolResponse)));
                    } catch (Exception e) {
                        log.error("Failed to serialize tool result", e);
                    }
                }

                ctx.emit("tool.result", Map.of(
                        "name", def.name,
                        "result", result,
                        "call_id", callId));
            }
            return result;
        };

        return FunctionCallback.builder()
                .function(def.name, wrapped)
                .description(def.description)
                .inputType((Class<I>) def.inputType)
                .build();
    }

    @Data
    public static class ToolDefinition {
        private final String name;
        private final String description;
        private final Function<?, ?> function;
        private final Class<?> inputType;
    }
}
