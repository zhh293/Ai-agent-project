export const SettingsPage = () => {
  return (
    <div className="min-h-screen bg-base px-6 py-12 text-text">
      <div className="mx-auto max-w-3xl space-y-6">
        <div className="glass-panel rounded-[26px] p-8">
          <p className="text-[11px] uppercase tracking-[0.4em] text-muted">Settings</p>
          <h2 className="font-display text-4xl text-text">Console Preferences</h2>
          <p className="mt-3 text-sm text-muted">
            调整连接、主题与调试策略，保持控制台一致的视觉语言。
          </p>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="glass-panel rounded-[22px] p-5">
            <div className="text-[11px] uppercase tracking-[0.35em] text-muted">API Base</div>
            <div className="mt-3 text-sm text-text/90">通过 Vite 代理配置后端地址</div>
          </div>
          <div className="glass-panel rounded-[22px] p-5">
            <div className="text-[11px] uppercase tracking-[0.35em] text-muted">Theme</div>
            <div className="mt-3 text-sm text-text/90">默认 Cursor 暗色极简主题</div>
          </div>
          <div className="glass-panel rounded-[22px] p-5">
            <div className="text-[11px] uppercase tracking-[0.35em] text-muted">Streaming</div>
            <div className="mt-3 text-sm text-text/90">实时事件流已启用</div>
          </div>
          <div className="glass-panel rounded-[22px] p-5">
            <div className="text-[11px] uppercase tracking-[0.35em] text-muted">Security</div>
            <div className="mt-3 text-sm text-text/90">敏感工具需要审批</div>
          </div>
        </div>
      </div>
    </div>
  );
};
