import { useEffect, useRef } from "react";
import { ApprovalModal } from "../components/ApprovalModal";
import { BrowserPanel } from "../components/BrowserPanel";
import { ChatWindow } from "../components/ChatWindow";
import { EventTimeline } from "../components/EventTimeline";
import { sendChat, confirmApproval } from "../services/sse_client";
import { useChatStore } from "../stores/chat_store";
import { useSessionStore } from "../stores/session_store";
import type { ChatMessage, RuntimeEvent } from "../types/event";

const now = () => new Date().toISOString();

export const ChatPage = () => {
  const {
    messages,
    events,
    agentState,
    isStreaming,
    approval,
    browserSteps,
    addEvent,
    addMessage,
    appendAssistantDelta,
    setAgentState,
    setStreaming,
    setApproval,
    addBrowserStep
  } = useChatStore();
  const { currentSessionId, createSession, hydrate } = useSessionStore();
  const streamRef = useRef<{ stop: () => void } | null>(null);

  useEffect(() => {
    hydrate();
  }, [hydrate]);

  const handleEvent = (event: RuntimeEvent) => {
    if (event.event === "ping") {
      return;
    }
    addEvent(event);
    if (event.event === "agent.state") {
      const state = (event.data.state as string) ?? "idle";
      setAgentState(state);
      setStreaming(state === "thinking");
      return;
    }
    if (event.event === "llm.stream.delta") {
      const delta = (event.data.delta as string) ?? "";
      appendAssistantDelta(delta);
      return;
    }
    if (event.event === "llm.error") {
      addMessage({
        id: crypto.randomUUID(),
        role: "system",
        content: `模型调用失败: ${String(event.data.error ?? "")}`,
        createdAt: now()
      });
      setStreaming(false);
      return;
    }
    if (event.event === "tool.approval_required") {
      setApproval({
        approvalId: String(event.data.approval_id ?? ""),
        tool: String(event.data.tool ?? ""),
        args: (event.data.args as Record<string, unknown>) ?? {}
      });
      return;
    }
    if (event.event === "tool.call") {
      const name = String(event.data.name ?? "");
      if (name === "browser_action") {
        const args = event.data.args as Record<string, unknown> | undefined;
        addBrowserStep({
          id: crypto.randomUUID(),
          action: String(args?.action ?? "action"),
          target: String(args?.target ?? ""),
          createdAt: now()
        });
      }
      return;
    }
    if (event.event === "tool.result") {
      const name = String(event.data.name ?? "");
      addMessage({
        id: crypto.randomUUID(),
        role: "tool",
        content: JSON.stringify(event.data.result ?? {}, null, 2),
        name,
        createdAt: now()
      });
      if (name === "browser_action") {
        const result = event.data.result as Record<string, unknown>;
        addBrowserStep({
          id: crypto.randomUUID(),
          action: String(result.action ?? "action"),
          status: String(result.status ?? ""),
          url: String(result.url ?? ""),
          screenshotPath: result.screenshot_path ? String(result.screenshot_path) : undefined,
          target: String(result.target ?? ""),
          createdAt: now()
        });
      }
      return;
    }
    if (event.event === "loop.end") {
      setStreaming(false);
    }
  };

  const handleSend = (message: string) => {
    const sessionId = currentSessionId ?? createSession();
    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: message,
      createdAt: now()
    };
    addMessage(userMessage);
    streamRef.current?.stop();
    setStreaming(true);
    streamRef.current = sendChat(
      { sessionId, message },
      (evt) => handleEvent(evt),
      () => {
        setStreaming(false);
      }
    );
  };

  const handleApproval = async (confirmed: boolean) => {
    if (!approval) return;
    await confirmApproval(approval.approvalId, confirmed);
    setApproval(null);
  };

  return (
    <div className="relative min-h-screen bg-base text-text">
      <div className="absolute inset-0 ambient opacity-90" />
      <div className="relative mx-auto flex min-h-screen max-w-6xl flex-col px-6 pb-12 pt-10">
        <div className="mb-8 grid gap-6 lg:grid-cols-[1fr_240px]">
          <div className="glass-panel rounded-[24px] px-5 py-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase tracking-[0.4em] text-muted">Session</div>
                <div className="text-sm text-text/90">{currentSessionId ?? "未建立"}</div>
              </div>
              <div className="flex items-center gap-3">
                <div className="text-[11px] uppercase tracking-[0.35em] text-muted">State</div>
                <div className="rounded-full border border-accent/40 bg-accentSoft px-4 py-1 text-[10px] uppercase tracking-[0.35em] text-accent">
                  {agentState}
                </div>
              </div>
            </div>
          </div>
          <div className="glass-panel flex items-center justify-between rounded-[24px] px-5 py-4">
            <div>
              <div className="text-[11px] uppercase tracking-[0.4em] text-muted">Telemetry</div>
              <div className="text-sm text-text/90">{events.length} events</div>
            </div>
            <div className="h-10 w-10 rounded-full border border-line/60 bg-panelSoft text-center text-[10px] uppercase leading-10 tracking-[0.35em] text-muted">
              {isStreaming ? "ON" : "OFF"}
            </div>
          </div>
        </div>
        <div className="grid flex-1 gap-6 lg:grid-cols-[1.4fr_0.9fr]">
          <ChatWindow messages={messages} isStreaming={isStreaming} onSend={handleSend} />
          <div className="flex flex-col gap-6">
            <EventTimeline events={events} agentState={agentState} />
            <BrowserPanel steps={browserSteps} />
          </div>
        </div>
      </div>
      <ApprovalModal
        open={!!approval}
        tool={approval?.tool ?? ""}
        args={approval?.args ?? {}}
        onConfirm={handleApproval}
      />
    </div>
  );
};
