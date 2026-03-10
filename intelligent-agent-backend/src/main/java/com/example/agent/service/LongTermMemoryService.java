package com.example.agent.service;

import com.example.agent.tools.ToolRegistry;
import com.fasterxml.jackson.annotation.JsonPropertyDescription;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.annotation.PostConstruct;
import lombok.Builder;
import lombok.Data;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.annotation.Configuration;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Replicates runtime/session/longTermMemoryStore.js
 * Provides simple JSON-based long-term memory.
 */
import org.springframework.ai.chat.messages.Message;

@Slf4j
@Configuration
@RequiredArgsConstructor
public class LongTermMemoryService {

    private final ToolRegistry toolRegistry;
    private final SecurityPolicyService securityPolicyService;
    private final ObjectMapper objectMapper;
    
    private final String MEMORY_DIR = "workspace/data/long-term-memory";
    private final String MEMORY_FILE = "memory.json";

    @PostConstruct
    public void registerTools() {
        toolRegistry.register("memory_write", "Write to long-term memory", this::writeEntry, MemoryWriteRequest.class);
        toolRegistry.register("memory_search", "Search long-term memory", this::searchEntries, MemorySearchRequest.class);
    }

    public void archiveMessages(List<Message> messages) {
        if (messages == null || messages.isEmpty()) return;
        
        StringBuilder summary = new StringBuilder("Archived conversation fragment:\n");
        for (Message m : messages) {
            summary.append(m.getMessageType()).append(": ").append(m.getContent()).append("\n");
        }
        
        try {
            MemoryStore store = loadStore();
            MemoryEntry entry = MemoryEntry.builder()
                    .id(UUID.randomUUID().toString())
                    .content(summary.toString())
                    .keywords(List.of("archive", "history"))
                    .updatedAt(Instant.now().toString())
                    .build();
            store.getEntries().add(entry);
            saveStore(store);
            log.info("Archived {} messages to long-term memory", messages.size());
        } catch (IOException e) {
            log.error("Failed to archive messages", e);
        }
    }

    private synchronized MemoryWriteResponse writeEntry(MemoryWriteRequest request) {
        // Permission check (simplified, assuming HIGH for local dev)
        if (!securityPolicyService.isToolAllowed("memory_write", SecurityPolicyService.PermissionLevel.HIGH)) {
            return new MemoryWriteResponse(false, "Permission denied");
        }

        try {
            MemoryStore store = loadStore();
            MemoryEntry entry = MemoryEntry.builder()
                    .id(UUID.randomUUID().toString())
                    .content(request.content())
                    .keywords(request.keywords())
                    .updatedAt(Instant.now().toString())
                    .build();
            store.getEntries().add(entry);
            saveStore(store);
            return new MemoryWriteResponse(true, entry.id());
        } catch (IOException e) {
            log.error("Failed to write memory", e);
            return new MemoryWriteResponse(false, e.getMessage());
        }
    }

    private MemorySearchResponse searchEntries(MemorySearchRequest request) {
        try {
            MemoryStore store = loadStore();
            List<MemoryEntry> results = store.getEntries().stream()
                    .filter(e -> e.getContent().contains(request.query()) || 
                                 (e.getKeywords() != null && e.getKeywords().contains(request.query())))
                    .limit(10)
                    .collect(Collectors.toList());
            return new MemorySearchResponse(results);
        } catch (IOException e) {
            log.error("Failed to search memory", e);
            return new MemorySearchResponse(List.of());
        }
    }

    private MemoryStore loadStore() throws IOException {
        Path path = Paths.get(MEMORY_DIR, MEMORY_FILE);
        if (!Files.exists(path)) {
            return new MemoryStore(new ArrayList<>());
        }
        return objectMapper.readValue(path.toFile(), MemoryStore.class);
    }

    private void saveStore(MemoryStore store) throws IOException {
        Path path = Paths.get(MEMORY_DIR, MEMORY_FILE);
        Files.createDirectories(path.getParent());
        objectMapper.writeValue(path.toFile(), store);
    }

    @Data
    public static class MemoryStore {
        private List<MemoryEntry> entries;
        
        public MemoryStore() { this.entries = new ArrayList<>(); }
        public MemoryStore(List<MemoryEntry> entries) { this.entries = entries; }
    }

    @Data
    @Builder
    public static class MemoryEntry {
        private String id;
        private String content;
        private List<String> keywords;
        private String updatedAt;
        public MemoryEntry() {}
        public MemoryEntry(String id, String content, List<String> keywords, String updatedAt) {
            this.id = id; this.content = content; this.keywords = keywords; this.updatedAt = updatedAt;
        }
    }

    public record MemoryWriteRequest(
        @JsonPropertyDescription("Content to store") String content,
        @JsonPropertyDescription("Keywords for indexing") List<String> keywords
    ) {}
    public record MemoryWriteResponse(boolean success, String id) {}

    public record MemorySearchRequest(@JsonPropertyDescription("Query string") String query) {}
    public record MemorySearchResponse(List<MemoryEntry> results) {}
}
