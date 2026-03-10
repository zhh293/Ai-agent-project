package com.example.agent.service;

import com.example.agent.common.event.RuntimeEventBus;
import com.example.agent.common.event.RuntimeEventPayload;
import lombok.Builder;
import lombok.Data;

import java.util.List;
import org.springframework.ai.chat.messages.Message;
import java.util.concurrent.atomic.AtomicLong;

@Data
@Builder
public class AgentLoopContext {
    private String sessionId;
    private String traceId;
    private int stepIndex;
    private int startHistoryIndex;
    private AtomicLong eventSeq;
    private RuntimeEventBus eventBus;
    private List<Message> history;

    // Default to LOW for safety if not specified
    @Builder.Default
    private SecurityPolicyService.PermissionLevel permissionLevel = SecurityPolicyService.PermissionLevel.LOW;

    private static final ThreadLocal<AgentLoopContext> holder = new ThreadLocal<>();

    public static void set(AgentLoopContext context) {
        holder.set(context);
    }

    public static AgentLoopContext get() {
        return holder.get();
    }

    public static void clear() {
        holder.remove();
    }

    public void emit(String event, Object payload) {
        if (eventBus == null)
            return;

        RuntimeEventPayload envelope = RuntimeEventPayload.builder()
                .traceId(traceId)
                .sessionId(sessionId)
                .stepIndex(stepIndex)
                .seq(eventSeq.incrementAndGet())
                .event(event)
                .payload(payload)
                .build();

        eventBus.publish("runtime.event", envelope);
    }
}
