package com.example.agent.common.event;

import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.Consumer;

@Slf4j
@Component
public class RuntimeEventBus {

    private final BlockingQueue<AgentEvent> queue = new LinkedBlockingQueue<>();
    private final List<Consumer<AgentEvent>> allSubscribers = new CopyOnWriteArrayList<>();
    private final Map<String, List<Consumer<AgentEvent>>> topicSubscribers = new ConcurrentHashMap<>();
    private final ExecutorService dispatcher = Executors.newSingleThreadExecutor();
    private final AtomicBoolean running = new AtomicBoolean(true);

    public RuntimeEventBus() {
        dispatcher.submit(this::dispatchLoop);
    }

    public void publish(String topic, Object payload) {
        if (topic.startsWith("ui.") || topic.startsWith("client.") || topic.startsWith("voice.")) {
            log.debug("[EventBus] Published event: {} Payload: {}", topic, payload);
        }
        queue.offer(new AgentEvent(topic, payload));
    }

    public Subscription subscribeAll(Consumer<AgentEvent> consumer) {
        allSubscribers.add(consumer);
        return () -> allSubscribers.remove(consumer);
    }

    public Subscription subscribe(String topic, Consumer<AgentEvent> consumer) {
        topicSubscribers.computeIfAbsent(topic, k -> new CopyOnWriteArrayList<>()).add(consumer);
        return () -> {
            List<Consumer<AgentEvent>> list = topicSubscribers.get(topic);
            if (list != null) {
                list.remove(consumer);
            }
        };
    }

    private void dispatchLoop() {
        while (running.get()) {
            try {
                AgentEvent event = queue.take();
                for (Consumer<AgentEvent> consumer : allSubscribers) {
                    consumer.accept(event);
                }
                List<Consumer<AgentEvent>> list = topicSubscribers.get(event.topic());
                if (list != null) {
                    for (Consumer<AgentEvent> consumer : list) {
                        consumer.accept(event);
                    }
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            } catch (Exception e) {
                log.error("Event dispatch error", e);
            }
        }
    }

    public record AgentEvent(String topic, Object payload, long timestamp) {
        public AgentEvent(String topic, Object payload) {
            this(topic, payload, System.currentTimeMillis());
        }
    }

    public interface Subscription {
        void close();
    }
}

// 那你告诉我这个生产者消费者模式从消息生产的源头开始到被消费的流程是什么样子的

// Builder

// 流程从“产生事件”到“前端被推送”是下面这条链路：

// 1)生产者发事件

// -

// 在 Agent
// 的执行流程里调用 context.emit(...)AgentLoopContext.java:L40-L54
//
// 2)事件进入队列

// -
// emit 内部调用 RuntimeEventBus.publish(...)RuntimeEventBus.java
//
// 3)分发线程持续消费

// -
// RuntimeEventBus 在构造时启动单线程，queue.take()
// 获取事件并依次回调所有订阅者
// RuntimeEventBus.java
//

// 4)消费者注册回调

// -
// SSE 管理类在
// startChat 时调用 eventBus.subscribe(...)
// 注册回调 AgentManager.java:L29-L55
//

// 5)
// SSE 推送到前端

// -
// 回调内部通过 SseEmitter.send(...)
// 把事件推给前端 AgentManager.java:L36-
// L49