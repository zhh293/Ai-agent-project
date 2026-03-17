import { useMemo, useState } from "react";
import type { ChatMessage } from "../types/event";

type ChatWindowProps = {
  messages: ChatMessage[];
  isStreaming: boolean;
  onSend: (message: string) => void;
};

const roleLabel = (role: string) => {
  if (role === "assistant") return "AGENT";
  if (role === "tool") return "TOOL";
  if (role === "system") return "SYSTEM";
  return "USER";
};

export const ChatWindow = ({ messages, isStreaming, onSend }: ChatWindowProps) => {
  const [input, setInput] = useState("");
  const lastMessageId = useMemo(() => messages[messages.length - 1]?.id, [messages]);

  const handleSend = () => {
    const trimmed = input.trim();
    if (!trimmed) return;
    onSend(trimmed);
    setInput("");
  };

  return (
    <div className="glass-panel noise flex h-full flex-col gap-6 rounded-[28px] p-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-[11px] uppercase tracking-[0.4em] text-muted">Dialogue Stream</p>
          <h2 className="font-display text-4xl text-text">Signal Console</h2>
        </div>
        <div className="rounded-full border border-line/70 px-4 py-2 text-[10px] uppercase tracking-[0.35em] text-muted">
          {isStreaming ? "Streaming" : "Idle"}
        </div>
      </div>
      <div className="scrollbar-slim flex-1 space-y-4 overflow-y-auto pr-3">
        {messages.map((message) => (
          <div
            key={message.id}
            className={`rounded-3xl border px-4 py-4 text-sm leading-6 ${message.role === "user"
                ? "border-accent/40 bg-accentSoft text-accent"
                : message.role === "assistant"
                  ? "border-white/10 bg-white/5 text-text"
                  : message.role === "tool"
                    ? "border-warning/40 bg-warning/10 text-warning"
                    : "border-white/10 bg-white/5 text-muted"
              }`}
          >
            <div className="mb-3 flex items-center justify-between text-[10px] uppercase tracking-[0.35em] text-muted/70">
              <span>{roleLabel(message.role)}</span>
              <span>{new Date(message.createdAt).toLocaleTimeString()}</span>
            </div>
            <p className="whitespace-pre-wrap">{message.content}</p>
          </div>
        ))}
        {isStreaming && lastMessageId && (
          <div className="rounded-3xl border border-white/10 bg-white/5 px-4 py-3 text-[10px] uppercase tracking-[0.35em] text-muted">
            Synthesizing response
          </div>
        )}
      </div>
      <div className="rounded-3xl border border-line/70 bg-panelSoft px-4 py-3">
        <div className="flex items-center gap-3">
          <input
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="输入指令，回车发送"
            className="w-full bg-transparent text-sm text-text outline-none"
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                handleSend();
              }
            }}
          />
          <button
            onClick={handleSend}
            className="rounded-full border border-accent/60 bg-accentSoft px-4 py-2 text-[10px] uppercase tracking-[0.35em] text-accent transition hover:bg-accent/10"
          >
            Send
          </button>
        </div>
      </div>
    </div>
  );
};
