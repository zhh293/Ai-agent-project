import type { RuntimeEvent } from "../types/event";

type ChatRequest = {
  sessionId: string | null;
  message: string;
};

type SSEClient = {
  stop: () => void;
};

const apiBase = "";

const parseEvent = (payload: string): RuntimeEvent | null => {
  const lines = payload.split("\n");
  let event = "";
  let data = "";
  for (const line of lines) {
    if (line.startsWith("event:")) {
      event = line.replace("event:", "").trim();
    } else if (line.startsWith("data:")) {
      data += line.replace("data:", "").trim();
    }
  }
  if (!event) {
    return null;
  }
  try {
    const parsed = data ? JSON.parse(data) : {};
    return { event, data: parsed };
  } catch {
    return { event, data: { raw: data } };
  }
};

export const sendChat = (
  request: ChatRequest,
  onEvent: (event: RuntimeEvent) => void,
  onError: (error: Error) => void
): SSEClient => {
  const controller = new AbortController();
  const run = async () => {
    try {
      const response = await fetch(`${apiBase}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: request.sessionId, message: request.message }),
        signal: controller.signal
      });
      if (!response.body) {
        throw new Error("SSE stream is unavailable");
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) {
          break;
        }
        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split("\n\n");
        buffer = parts.pop() ?? "";
        for (const chunk of parts) {
          const parsed = parseEvent(chunk.trim());
          if (parsed) {
            onEvent(parsed);
          }
        }
      }
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") {
        return;
      }
      onError(error as Error);
    }
  };
  run();
  return { stop: () => controller.abort() };
};

export const confirmApproval = async (approvalId: string, confirmed: boolean) => {
  const response = await fetch(`${apiBase}/api/confirm`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ approval_id: approvalId, confirmed })
  });
  if (!response.ok) {
    throw new Error("Approval request failed");
  }
  return response.json();
};
