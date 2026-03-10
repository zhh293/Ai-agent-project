package com.example.agent.manager;

import com.example.agent.common.event.RuntimeEventBus;
import com.example.agent.common.event.RuntimeEventPayload;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.io.IOException;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

public class AgentManagerConsumerCopy {

    private final RuntimeEventBus eventBus;
    private final Map<String, SseEmitter> emitters = new ConcurrentHashMap<>();
    private final Map<String, RuntimeEventBus.Subscription> subscriptions = new ConcurrentHashMap<>();

    public AgentManagerConsumerCopy(RuntimeEventBus eventBus) {
        this.eventBus = eventBus;
    }

    public SseEmitter startChat(String sessionId) {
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

        return emitter;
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
