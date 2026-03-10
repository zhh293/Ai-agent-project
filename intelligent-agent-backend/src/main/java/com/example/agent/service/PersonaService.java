package com.example.agent.service;

import lombok.Data;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.yaml.snakeyaml.Yaml;

import java.io.FileInputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Map;

/**
 * Replicates runtime/persona/personaLoader.js and personaProfileStore.js
 * Loads Persona identity and profile from filesystem.
 */
@Slf4j
@Service
public class PersonaService {

    private static final String DEFAULT_PERSONA_DIR = "workspace/persona";
    private final Yaml yaml = new Yaml();

    public String buildSystemPrompt() {
        StringBuilder prompt = new StringBuilder();
        
        // 1. Load Persona Content
        prompt.append(loadContent("SOUL.md")).append("\n\n");
        prompt.append(loadContent("IDENTITY.md")).append("\n\n");
        prompt.append(loadContent("USER.md")).append("\n\n");
        
        // 2. Load Profile Guidance
        Map<String, Object> profile = loadProfile();
        if (profile != null) {
            Map<String, Object> addressing = (Map<String, Object>) profile.get("addressing");
            if (addressing != null) {
                prompt.append("You should address the user as: ")
                      .append(addressing.getOrDefault("default_user_title", "User"))
                      .append("\n");
            }
        }

        return prompt.toString();
    }

    private String loadContent(String filename) {
        try {
            Path path = Paths.get(DEFAULT_PERSONA_DIR, filename);
            if (Files.exists(path)) {
                return Files.readString(path);
            }
        } catch (IOException e) {
            log.warn("Failed to load persona file: {}", filename);
        }
        return "";
    }

    private Map<String, Object> loadProfile() {
        try {
            Path path = Paths.get(DEFAULT_PERSONA_DIR, "profile.yaml");
            if (Files.exists(path)) {
                try (FileInputStream fis = new FileInputStream(path.toFile())) {
                    return yaml.load(fis);
                }
            }
        } catch (IOException e) {
            log.warn("Failed to load profile.yaml");
        }
        return null;
    }
}
