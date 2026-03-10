package com.example.agent.model;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;
import org.springframework.ai.chat.messages.AssistantMessage;
import org.springframework.ai.chat.messages.Message;
import org.springframework.ai.chat.messages.MessageType;
import org.springframework.ai.chat.messages.SystemMessage;
import org.springframework.ai.chat.messages.ToolResponseMessage;
import org.springframework.ai.chat.messages.UserMessage;
import org.springframework.ai.model.function.FunctionCall;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@JsonInclude(JsonInclude.Include.NON_NULL)
public class MessageDTO {
    
    private String role;
    private String content;
    
    // For Assistant Message with Tool Calls
    @JsonProperty("tool_calls")
    private List<ToolCallDTO> toolCalls;
    
    // For Tool Response Message
    @JsonProperty("tool_responses")
    private List<ToolResponseDTO> toolResponses;

    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    public static class ToolCallDTO {
        private String type; // "function"
        private String id;
        private FunctionCallDTO function;
    }

    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    public static class FunctionCallDTO {
        private String name;
        private String arguments;
    }

    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    public static class ToolResponseDTO {
        private String id;
        private String name;
        private String output;
    }

    // Convert from Spring AI Message to DTO
    public static MessageDTO fromSpringMessage(Message message) {
        MessageDTO dto = new MessageDTO();
        dto.setRole(message.getMessageType().getValue());
        dto.setContent(message.getContent());

        if (message instanceof AssistantMessage am) {
            // Handle Tool Calls (Spring AI might store them differently depending on version, 
            // but usually AssistantMessage has toolCalls)
            // Note: Spring AI 1.0.0+ AssistantMessage might not expose toolCalls directly in all versions easily
            // We assume standard behavior or check properties.
            // Actually, AssistantMessage in recent versions has getToolCalls()
             if (am.getToolCalls() != null && !am.getToolCalls().isEmpty()) {
                 dto.setToolCalls(am.getToolCalls().stream()
                         .map(tc -> new ToolCallDTO(tc.type(), tc.id(), 
                                 new FunctionCallDTO(tc.name(), tc.arguments())))
                         .collect(Collectors.toList()));
             }
        } else if (message instanceof ToolResponseMessage trm) {
            dto.setToolResponses(trm.getResponses().stream()
                    .map(tr -> new ToolResponseDTO(tr.id(), tr.name(), tr.output()))
                    .collect(Collectors.toList()));
        }
        
        return dto;
    }

    // Convert from DTO to Spring AI Message
    public Message toSpringMessage() {
        switch (MessageType.fromValue(role)) {
            case USER:
                return new UserMessage(content);
            case SYSTEM:
                return new SystemMessage(content);
            case ASSISTANT:
                if (toolCalls != null && !toolCalls.isEmpty()) {
                    List<AssistantMessage.ToolCall> springToolCalls = toolCalls.stream()
                            .map(tc -> new AssistantMessage.ToolCall(tc.getId(), "function", tc.getFunction().getName(), tc.getFunction().getArguments()))
                            .collect(Collectors.toList());
                    return new AssistantMessage(content, Map.of(), springToolCalls);
                }
                return new AssistantMessage(content);
            case TOOL:
                if (toolResponses != null && !toolResponses.isEmpty()) {
                    List<ToolResponseMessage.ToolResponse> responses = toolResponses.stream()
                            .map(tr -> new ToolResponseMessage.ToolResponse(tr.getId(), tr.getName(), tr.getOutput()))
                            .collect(Collectors.toList());
                    return new ToolResponseMessage(responses);
                }
                return new ToolResponseMessage(List.of()); // Should not happen ideally
            default:
                return new UserMessage(content); // Fallback
        }
    }
}
