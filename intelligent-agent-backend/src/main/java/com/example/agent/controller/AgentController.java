package com.example.agent.controller;

import com.example.agent.manager.AgentManager;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class AgentController {

    private final AgentManager agentManager;

    /**
     * 流式聊天接口，推送思考过程、工具调用和状态变更
     */
    @GetMapping(value = "/chat", produces = "text/event-stream")
    public SseEmitter chat(@RequestParam String sessionId, @RequestParam String message) {
        return agentManager.startChat(sessionId, message);
    }

    /**
     * 确认或拒绝敏感工具调用
     */
    @PostMapping("/confirm")
    public void confirm(@RequestParam String approvalId, @RequestParam String sessionId, @RequestParam boolean confirmed) {
        agentManager.confirmTool(approvalId, sessionId, confirmed);
    }
}
