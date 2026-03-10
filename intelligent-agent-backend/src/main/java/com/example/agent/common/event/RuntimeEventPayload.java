package com.example.agent.common.event;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Builder;
import lombok.Data;

@Data
@Builder
public class RuntimeEventPayload {
    @JsonProperty("trace_id")
    private String traceId;

    @JsonProperty("session_id")
    private String sessionId;

    @JsonProperty("step_index")
    private Integer stepIndex;

    @JsonProperty("seq")
    private Long seq;

    @JsonProperty("event")
    private String event;

    @JsonProperty("source")
    @Builder.Default
    private String source = "runtime";

    @JsonProperty("payload")
    private Object payload;
}
