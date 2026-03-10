package com.example.agent.service;

import lombok.Data;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CompletableFuture;

/**
 * Manages pending approvals for sensitive tool execution.
 */
@Slf4j
@Service
public class ApprovalService {

    private final Map<String, PendingApproval> pendingApprovals = new ConcurrentHashMap<>();

    public String createApproval(String sessionId, String toolName, Object args) {
        String approvalId = UUID.randomUUID().toString();
        PendingApproval approval = new PendingApproval(approvalId, sessionId, toolName, args);
        pendingApprovals.put(approvalId, approval);
        log.info("Created approval {} for tool {}", approvalId, toolName);
        return approvalId;
    }

    public PendingApproval getApproval(String approvalId) {
        return pendingApprovals.get(approvalId);
    }

    public void resolveApproval(String approvalId, boolean approved) {
        PendingApproval approval = pendingApprovals.remove(approvalId);
        if (approval != null) {
            approval.getFuture().complete(approved);
        }
    }

    @Data
    public static class PendingApproval {
        private final String id;
        private final String sessionId;
        private final String toolName;
        private final Object args;
        private final CompletableFuture<Boolean> future = new CompletableFuture<>();

        public PendingApproval(String id, String sessionId, String toolName, Object args) {
            this.id = id;
            this.sessionId = sessionId;
            this.toolName = toolName;
            this.args = args;
        }
    }
}
