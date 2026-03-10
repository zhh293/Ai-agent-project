package com.example.agent.manager;

import com.example.agent.common.event.RuntimeEventBus;
import com.example.agent.common.event.RuntimeEventPayload;
import com.example.agent.service.AgentLoopService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.io.IOException;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

@Slf4j
@Component
@RequiredArgsConstructor
public class AgentManager {

    private final AgentLoopService agentLoopService;
    private final RuntimeEventBus eventBus;
    private final Map<String, SseEmitter> emitters = new ConcurrentHashMap<>();
    private final ExecutorService executor = Executors.newCachedThreadPool();
    private final Map<String, RuntimeEventBus.Subscription> subscriptions = new ConcurrentHashMap<>();

    public SseEmitter startChat(String sessionId, String userMessage) {
        SseEmitter emitter = new SseEmitter(0L);
        emitters.put(sessionId, emitter);

        RuntimeEventBus.Subscription subscription = eventBus.subscribe("runtime.event", event -> {
            if (!(event.payload() instanceof RuntimeEventPayload payload)) {
                return;
            }
            if (!sessionId.equals(payload.getSessionId())) {
                return;
            }
            try {
                emitter.send(SseEmitter.event().name(payload.getEvent()).data(payload.getPayload()));
            } catch (IOException e) {
                cleanup(sessionId);
            }
        });
        subscriptions.put(sessionId, subscription);

        emitter.onCompletion(() -> cleanup(sessionId));
        emitter.onTimeout(() -> cleanup(sessionId));
        emitter.onError(e -> cleanup(sessionId));

        executor.submit(() -> {
            try {
                agentLoopService.runLoop(sessionId, userMessage);
            } catch (Exception e) {
                log.error("Loop error", e);
                try {
                    emitter.send(SseEmitter.event().name("error").data(e.getMessage()));
                } catch (IOException ex) {
                    // ignore
                }
            }
        });

        return emitter;
    }

    public void confirmTool(String approvalId, String sessionId, boolean confirmed) {
        agentLoopService.resumeLoop(approvalId, confirmed);
    }

    private void cleanup(String sessionId) {
        emitters.remove(sessionId);
        RuntimeEventBus.Subscription sub = subscriptions.remove(sessionId);
        if (sub != null) {
            try {
                sub.close();
            } catch (Exception ignored) {
            }
        }
    }
}
