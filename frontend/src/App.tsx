import { NavLink, Route, Routes } from "react-router-dom";
import { ChatPage } from "./pages/ChatPage";
import { SettingsPage } from "./pages/SettingsPage";

const App = () => {
  return (
    <div className="min-h-screen bg-base text-text">
      <div className="relative overflow-hidden border-b border-line/60">
        <div className="absolute inset-0 bg-aurora opacity-70" />
        <div className="relative mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
          <div className="flex items-center gap-4">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl border border-line/60 bg-panel text-base font-semibold text-accent shadow-glow">
              A
            </div>
            <div>
              <div className="text-[11px] uppercase tracking-[0.4em] text-muted">Intelligent Agent</div>
              <div className="font-display text-3xl text-text">Cursor Console</div>
            </div>
          </div>
          <div className="flex items-center gap-3 text-[11px] uppercase tracking-[0.35em]">
            <NavLink
              to="/"
              className={({ isActive }) =>
                `rounded-full border px-5 py-2 transition ${isActive ? "border-accent/70 bg-accentSoft text-accent" : "border-line/80 text-muted hover:border-accent/50"}`
              }
            >
              Console
            </NavLink>
            <NavLink
              to="/settings"
              className={({ isActive }) =>
                `rounded-full border px-5 py-2 transition ${isActive ? "border-accent/70 bg-accentSoft text-accent" : "border-line/80 text-muted hover:border-accent/50"}`
              }
            >
              Settings
            </NavLink>
          </div>
        </div>
      </div>
      <Routes>
        <Route path="/" element={<ChatPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Routes>
    </div>
  );
};

export default App;
