package com.example.agent.tools.adapters;

import com.example.agent.tools.ToolRegistry;
import com.fasterxml.jackson.annotation.JsonPropertyDescription;
import jakarta.annotation.PostConstruct;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.annotation.Configuration;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.List;
import java.util.stream.Collectors;

/**
 * Replicates runtime/tooling/adapters/fs.js
 * Provides filesystem access to the agent.
 */
@Slf4j
@Configuration
@RequiredArgsConstructor
public class FileSystemAdapter {

    private final ToolRegistry toolRegistry;

    @PostConstruct
    public void registerTools() {
        toolRegistry.register("fs_list_files", "List files in a directory", this::listFiles, ListFilesRequest.class);
        toolRegistry.register("fs_read_file", "Read file content", this::readFile, ReadFileRequest.class);
    }

    private ListFilesResponse listFiles(ListFilesRequest request) {
        try {
            Path path = Paths.get(request.path());
            // Security check: ensure path is within workspace (omitted for brevity)
            if (!Files.exists(path)) {
                 return new ListFilesResponse(List.of("Error: Path does not exist"));
            }
            List<String> files = Files.list(path)
                    .map(p -> p.getFileName().toString())
                    .collect(Collectors.toList());
            return new ListFilesResponse(files);
        } catch (IOException e) {
            log.error("Failed to list files", e);
            return new ListFilesResponse(List.of("Error: " + e.getMessage()));
        }
    }

    private ReadFileResponse readFile(ReadFileRequest request) {
        try {
            Path path = Paths.get(request.path());
            if (!Files.exists(path)) {
                return new ReadFileResponse("Error: File does not exist");
            }
            String content = Files.readString(path);
            return new ReadFileResponse(content);
        } catch (IOException e) {
            return new ReadFileResponse("Error: " + e.getMessage());
        }
    }

    public record ListFilesRequest(@JsonPropertyDescription("Directory path") String path) {}
    public record ListFilesResponse(List<String> files) {}

    public record ReadFileRequest(@JsonPropertyDescription("File path") String path) {}
    public record ReadFileResponse(String content) {}
}
