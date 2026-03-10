package com.example.agent.common.event;

import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Sinks;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Reactor-based event bus (original version).
 */
@Slf4j
@Component
public class RuntimeEventBusReactor {

    private final Sinks.Many<AgentEvent> eventSink;
    private final Map<String, Sinks.Many<AgentEvent>> topicSinks;

    public RuntimeEventBusReactor() {
        this.eventSink = Sinks.many().multicast().onBackpressureBuffer();
        this.topicSinks = new ConcurrentHashMap<>();
    }

    public void publish(String topic, Object payload) {
        if (topic.startsWith("ui.") || topic.startsWith("client.") || topic.startsWith("voice.")) {
            log.debug("[EventBus] Published event: {} Payload: {}", topic, payload);
        }

        AgentEvent event = new AgentEvent(topic, payload);
        this.eventSink.tryEmitNext(event);
        topicSinks.computeIfAbsent(topic, k -> Sinks.many().multicast().onBackpressureBuffer())
                .tryEmitNext(event);
    }

    public Flux<AgentEvent> subscribeAll() {
        return this.eventSink.asFlux();
    }

    public Flux<AgentEvent> subscribe(String topic) {
        return topicSinks.computeIfAbsent(topic, k -> Sinks.many().multicast().onBackpressureBuffer())
                .asFlux();
    }

    public record AgentEvent(String topic, Object payload, long timestamp) {
        public AgentEvent(String topic, Object payload) {
            this(topic, payload, System.currentTimeMillis());
        }
    }
}
