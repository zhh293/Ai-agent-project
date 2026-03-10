package com.example.agent.service;

import com.example.agent.model.SessionData;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.messages.Message;
import org.springframework.stereotype.Service;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

@Slf4j
@Service
@RequiredArgsConstructor
public class MemoryService {

    private final ObjectMapper objectMapper;
    private final LongTermMemoryService longTermMemoryService;
    private final String WORKSPACE_DIR = "workspace/sessions";
    private final Map<String, SessionData> sessionCache = new ConcurrentHashMap<>();
    private static final int MAX_MESSAGES = 12;

    public List<Message> loadHistory(String sessionId) {
        if (sessionCache.containsKey(sessionId)) {
            return sessionCache.get(sessionId).toMessages();
        }

        File file = getSessionFile(sessionId);
        if (file.exists()) {
            try {
                SessionData sessionData = objectMapper.readValue(file, SessionData.class);
                sessionCache.put(sessionId, sessionData);
                return sessionData.toMessages();
            } catch (IOException e) {
                log.error("Failed to load session {}", sessionId, e);
            }
        }
        return new ArrayList<>();
    }

    public void saveHistory(String sessionId, List<Message> history) {
        // Sliding Window Logic
        if (history.size() > MAX_MESSAGES) {
            int startIndex = 0;
            if (!history.isEmpty()
                    && history.get(0).getMessageType() == org.springframework.ai.chat.messages.MessageType.SYSTEM) {
                startIndex = 1;
            }

            int toRemove = history.size() - MAX_MESSAGES;
            if (toRemove > 0 && startIndex < history.size()) {
                // Ensure we don't remove more than available after startIndex
                int availableToRemove = history.size() - startIndex;
                int count = Math.min(toRemove, availableToRemove);

                if (count > 0) {
                    List<Message> toArchive = new ArrayList<>(history.subList(startIndex, startIndex + count));
                    longTermMemoryService.archiveMessages(toArchive);
                    history.subList(startIndex, startIndex + count).clear();
                }
            }
        }

        SessionData sessionData = sessionCache.get(sessionId);
        if (sessionData == null) {
            sessionData = loadSession(sessionId);
            if (sessionData == null) {
                sessionData = new SessionData();
                sessionData.setSessionId(sessionId);
            }
        }

        List<com.example.agent.model.MessageDTO> messageDTOs = history.stream()
                .map(com.example.agent.model.MessageDTO::fromSpringMessage)
                .collect(java.util.stream.Collectors.toList());
        sessionData.setMessages(messageDTOs);

        saveSession(sessionId, sessionData);
    }

    public SessionData loadSession(String sessionId) {
        if (sessionCache.containsKey(sessionId)) {
            return sessionCache.get(sessionId);
        }
        File file = getSessionFile(sessionId);
        if (file.exists()) {
            try {
                SessionData sessionData = objectMapper.readValue(file, SessionData.class);
                sessionCache.put(sessionId, sessionData);
                return sessionData;
            } catch (IOException e) {
                log.error("Failed to load session {}", sessionId, e);
            }
        }
        return null;
    }

    public void saveSession(String sessionId, SessionData sessionData) {
        sessionCache.put(sessionId, sessionData);
        try {
            File file = getSessionFile(sessionId);
            Files.createDirectories(file.getParentFile().toPath());
            objectMapper.writeValue(file, sessionData);
        } catch (IOException e) {
            log.error("Failed to save session {}", sessionId, e);
        }
    }

    private File getSessionFile(String sessionId) {
        return Paths.get(WORKSPACE_DIR, sessionId + ".json").toFile();
    }
}
