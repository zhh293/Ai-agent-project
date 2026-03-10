package com.example.agent.model;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;
import org.springframework.ai.chat.messages.Message;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class SessionData {

    @JsonProperty("session_id")
    private String sessionId;

    @JsonProperty("messages")
    private List<MessageDTO> messages = new ArrayList<>();

    @JsonProperty("memory")
    private Map<String, Object> memory; // Placeholder for memory index if needed

    @JsonProperty("settings")
    private Map<String, Object> settings;

    public List<Message> toMessages() {
        if (messages == null) return new ArrayList<>();
        return messages.stream()
                .map(MessageDTO::toSpringMessage)
                .collect(Collectors.toList());
    }

    public static SessionData from(String sessionId, List<Message> messages, Map<String, Object> memory, Map<String, Object> settings) {
        List<MessageDTO> dtos = messages.stream()
                .map(MessageDTO::fromSpringMessage)
                .collect(Collectors.toList());
        
        return SessionData.builder()
                .sessionId(sessionId)
                .messages(dtos)
                .memory(memory)
                .settings(settings)
                .build();
    }
}
