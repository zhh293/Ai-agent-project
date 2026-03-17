type BrowserStep = {
  id: string;
  action: string;
  status?: string;
  url?: string;
  screenshotPath?: string;
  target?: string;
  createdAt: string;
};

type BrowserPanelProps = {
  steps: BrowserStep[];
};

export const BrowserPanel = ({ steps }: BrowserPanelProps) => {
  return (
    <div className="glass-panel rounded-[28px] p-5">
      <div className="mb-4">
        <p className="text-[11px] uppercase tracking-[0.4em] text-muted">Browser Ops</p>
        <h3 className="font-display text-2xl text-text">Visual Trace</h3>
      </div>
      <div className="scrollbar-slim max-h-[380px] space-y-4 overflow-y-auto pr-2">
        {steps.length === 0 ? (
          <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-[10px] uppercase tracking-[0.35em] text-muted">
            No browser actions
          </div>
        ) : (
          steps.map((step) => (
            <div key={step.id} className="rounded-2xl border border-white/10 bg-white/5 p-3">
              <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.35em] text-muted/70">
                <span>{step.action}</span>
                <span>{new Date(step.createdAt).toLocaleTimeString()}</span>
              </div>
              <div className="mt-2 space-y-1 text-xs text-text/90">
                {step.url && <div>URL: {step.url}</div>}
                {step.target && <div>Target: {step.target}</div>}
                {step.status && <div>Status: {step.status}</div>}
              </div>
              {step.screenshotPath && (
                <div className="mt-3 overflow-hidden rounded-xl border border-white/10">
                  <img
                    src={step.screenshotPath}
                    alt="screenshot"
                    className="h-40 w-full object-cover"
                  />
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
};
