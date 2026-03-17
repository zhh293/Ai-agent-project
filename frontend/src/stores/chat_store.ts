import { create } from "zustand";
import type { ChatMessage, RuntimeEvent } from "../types/event";

type ApprovalState = {
  approvalId: string;
  tool: string;
  args: Record<string, unknown>;
};

type BrowserStep = {
  id: string;
  action: string;
  status?: string;
  url?: string;
  screenshotPath?: string;
  target?: string;
  createdAt: string;
};

type ChatState = {
  messages: ChatMessage[];
  events: RuntimeEvent[];
  agentState: string;
  isStreaming: boolean;
  approval: ApprovalState | null;
  browserSteps: BrowserStep[];
  addEvent: (event: RuntimeEvent) => void;
  addMessage: (message: ChatMessage) => void;
  appendAssistantDelta: (delta: string) => void;
  setAgentState: (state: string) => void;
  setStreaming: (value: boolean) => void;
  setApproval: (approval: ApprovalState | null) => void;
  addBrowserStep: (step: BrowserStep) => void;
  reset: () => void;
};

const newId = () => crypto.randomUUID();

export const useChatStore = create<ChatState>((set, get) => ({
  messages: [],
  events: [],
  agentState: "idle",
  isStreaming: false,
  approval: null,
  browserSteps: [],
  addEvent: (event) =>
    set((state) => ({
      events: [...state.events, event]
    })),
  addMessage: (message) =>
    set((state) => ({
      messages: [...state.messages, message]
    })),
  appendAssistantDelta: (delta) => {
    const { messages } = get();
    const last = messages[messages.length - 1];
    if (!last || last.role !== "assistant") {
      const next: ChatMessage = {
        id: newId(),
        role: "assistant",
        content: delta,
        createdAt: new Date().toISOString()
      };
      set({ messages: [...messages, next] });
      return;
    }
    const updated = {
      ...last,
      content: `${last.content}${delta}`
    };
    set({ messages: [...messages.slice(0, -1), updated] });
  },
  setAgentState: (state) => set({ agentState: state }),
  setStreaming: (value) => set({ isStreaming: value }),
  setApproval: (approval) => set({ approval }),
  addBrowserStep: (step) =>
    set((state) => ({
      browserSteps: [step, ...state.browserSteps]
    })),
  reset: () =>
    set({
      messages: [],
      events: [],
      agentState: "idle",
      isStreaming: false,
      approval: null,
      browserSteps: []
    })
}));
