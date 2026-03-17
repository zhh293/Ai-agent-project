export type RuntimeEvent = {
  event: string;
  data: Record<string, unknown>;
};

export type MessageRole = "user" | "assistant" | "tool" | "system";

export type ChatMessage = {
  id: string;
  role: MessageRole;
  content: string;
  name?: string;
  createdAt: string;
};
