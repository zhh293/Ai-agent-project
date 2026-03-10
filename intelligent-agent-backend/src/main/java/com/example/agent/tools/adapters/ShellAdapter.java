package com.example.agent.tools.adapters;

import com.example.agent.service.AgentLoopContext;
import com.example.agent.service.SecurityPolicyService;
import com.example.agent.tools.ToolRegistry;
import com.fasterxml.jackson.annotation.JsonPropertyDescription;
import jakarta.annotation.PostConstruct;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.annotation.Configuration;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;

/**
 * Replicates runtime/tooling/adapters/shell.js
 * Provides shell command execution capabilities.
 */
@Slf4j
@Configuration
@RequiredArgsConstructor
public class ShellAdapter {

    private final ToolRegistry toolRegistry;
    private final SecurityPolicyService securityPolicyService;

    @PostConstruct
    public void registerTools() {
        toolRegistry.register("shell_exec", "Execute a shell command", this::exec, ShellExecRequest.class);
    }

    private ShellExecResponse exec(ShellExecRequest request) {
        log.info("Executing shell command: {}", request.command());

        // Security Check
        AgentLoopContext ctx = AgentLoopContext.get();
        if (ctx != null) {
            if (!securityPolicyService.isShellCommandAllowed(request.command(), ctx.getPermissionLevel())) {
                return new ShellExecResponse("", "Command denied by security policy", -1, "Permission Denied");
            }
        }

        try {
            // Security Warning: In a real production system, this must be strictly
            // sandboxed!
            ProcessBuilder builder = new ProcessBuilder();
            if (System.getProperty("os.name").toLowerCase().contains("win")) {
                builder.command("cmd.exe", "/c", request.command());
            } else {
                builder.command("sh", "-c", request.command());
            }

            Process process = builder.start();
            boolean finished = process.waitFor(30, TimeUnit.SECONDS);

            String stdout = new BufferedReader(new InputStreamReader(process.getInputStream()))
                    .lines().collect(Collectors.joining("\n"));
            String stderr = new BufferedReader(new InputStreamReader(process.getErrorStream()))
                    .lines().collect(Collectors.joining("\n"));

            if (!finished) {
                process.destroyForcibly();
                return new ShellExecResponse(stdout, stderr, -1, "Timeout");
            }

            return new ShellExecResponse(stdout, stderr, process.exitValue(), null);
        } catch (Exception e) {
            log.error("Shell execution failed", e);
            return new ShellExecResponse("", e.getMessage(), -1, "Execution Error");
        }
    }

    public record ShellExecRequest(@JsonPropertyDescription("Command to execute") String command) {
    }

    public record ShellExecResponse(String stdout, String stderr, int exitCode, String error) {
    }
}
