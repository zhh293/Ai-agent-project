package com.example.agent.tools.adapters;

import com.example.agent.tools.ToolRegistry;
import com.fasterxml.jackson.annotation.JsonPropertyDescription;
import jakarta.annotation.PostConstruct;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.annotation.Configuration;

/**
 * Replicates runtime/tooling/adapters/voice.js
 * Provides TTS capabilities.
 */
@Slf4j
@Configuration
@RequiredArgsConstructor
public class VoiceAdapter {

    private final ToolRegistry toolRegistry;

    @PostConstruct
    public void registerTools() {
        toolRegistry.register("voice_tts", "Generate speech from text", this::tts, TtsRequest.class);
    }

    private TtsResponse tts(TtsRequest request) {
        log.info("TTS Request: {}", request.text());
        // Mock implementation for demonstration
        // In a real scenario, this would call Aliyun/OpenAI TTS API
        return new TtsResponse("audio_data_placeholder_base64", "mock_format", 0);
    }

    public record TtsRequest(@JsonPropertyDescription("Text to speak") String text) {}
    public record TtsResponse(String audioData, String format, int durationSec) {}
}
