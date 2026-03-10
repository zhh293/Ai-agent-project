package com.example.agent.service;

import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.Set;

/**
 * Replicates runtime/security/sessionPermissionPolicy.js
 * Manages tool execution permissions.
 */
@Slf4j
@Service
public class SecurityPolicyService {

    private static final Set<String> LOW_SHELL_BINS = Set.of(
            "pwd", "ls", "cat", "head", "tail", "grep", "find", "wc", "stat",
            "mkdir", "touch", "cp", "mv", "rm");

    private static final Set<String> MEDIUM_EXTRA_SHELL_BINS = Set.of(
            "echo", "curl", "neofetch", "uname", "whoami", "date", "env", "which");

    public enum PermissionLevel {
        LOW, MEDIUM, HIGH
    }

    public boolean isToolAllowed(String toolName, PermissionLevel level) {
        if ("persona.update_profile".equals(toolName))
            return true;
        if ("memory_write".equals(toolName))
            return level == PermissionLevel.HIGH;
        if ("memory_search".equals(toolName))
            return level != PermissionLevel.LOW;

        // Shell commands are checked inside the shell adapter usually,
        // but here we check if the tool itself is permitted.
        // For simple tool names, we default to allow, but adapters must check args.
        return true;
    }

    public boolean isShellCommandAllowed(String command, PermissionLevel level) {
        if (level == PermissionLevel.HIGH)
            return true;

        String bin = command.split("\\s+")[0];
        if (level == PermissionLevel.LOW) {
            return LOW_SHELL_BINS.contains(bin);
        }
        if (level == PermissionLevel.MEDIUM) {
            return LOW_SHELL_BINS.contains(bin) || MEDIUM_EXTRA_SHELL_BINS.contains(bin);
        }
        return false;
    }
}
