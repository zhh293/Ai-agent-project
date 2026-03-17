import { create } from "zustand";

type SessionItem = {
  id: string;
  createdAt: string;
};

type SessionState = {
  currentSessionId: string | null;
  sessions: SessionItem[];
  setCurrentSession: (id: string) => void;
  createSession: () => string;
  hydrate: () => void;
};

const storageKey = "agent_sessions";

const loadStored = (): SessionItem[] => {
  const raw = localStorage.getItem(storageKey);
  if (!raw) {
    return [];
  }
  try {
    const parsed = JSON.parse(raw) as SessionItem[];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
};

const saveStored = (sessions: SessionItem[]) => {
  localStorage.setItem(storageKey, JSON.stringify(sessions));
};

export const useSessionStore = create<SessionState>((set, get) => ({
  currentSessionId: null,
  sessions: [],
  setCurrentSession: (id) => set({ currentSessionId: id }),
  createSession: () => {
    const id = crypto.randomUUID();
    const session = { id, createdAt: new Date().toISOString() };
    const next = [session, ...get().sessions];
    saveStored(next);
    set({ currentSessionId: id, sessions: next });
    return id;
  },
  hydrate: () => {
    const sessions = loadStored();
    const current = sessions[0]?.id ?? null;
    set({ sessions, currentSessionId: current });
  }
}));
