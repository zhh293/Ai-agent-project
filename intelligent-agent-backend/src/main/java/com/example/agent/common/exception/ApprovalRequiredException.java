package com.example.agent.common.exception;

import lombok.Getter;

public class ApprovalRequiredException extends RuntimeException {
    @Getter
    private final String approvalId;
    
    public ApprovalRequiredException(String approvalId) {
        super("Approval required: " + approvalId);
        this.approvalId = approvalId;
    }
}
