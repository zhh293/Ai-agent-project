type ApprovalModalProps = {
  open: boolean;
  tool: string;
  args: Record<string, unknown>;
  onConfirm: (approved: boolean) => void;
};

export const ApprovalModal = ({ open, tool, args, onConfirm }: ApprovalModalProps) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur">
      <div className="w-full max-w-lg rounded-3xl border border-line/80 bg-panel p-6 shadow-glow">
        <div className="mb-4">
          <p className="text-[11px] uppercase tracking-[0.4em] text-muted">Approval Required</p>
          <h3 className="font-display text-2xl text-text">Tool Execution Gate</h3>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/5 p-4 text-sm text-text/90">
          <div className="mb-2 text-[10px] uppercase tracking-[0.35em] text-muted/70">Tool</div>
          <div className="text-accent">{tool}</div>
          <div className="mt-4 text-[10px] uppercase tracking-[0.35em] text-muted/70">Args</div>
          <pre className="mt-2 whitespace-pre-wrap text-xs leading-5 text-text/90">
            {JSON.stringify(args, null, 2)}
          </pre>
        </div>
        <div className="mt-6 flex items-center justify-end gap-3">
          <button
            onClick={() => onConfirm(false)}
            className="rounded-full border border-danger/40 bg-danger/10 px-4 py-2 text-[10px] uppercase tracking-[0.35em] text-danger"
          >
            Reject
          </button>
          <button
            onClick={() => onConfirm(true)}
            className="rounded-full border border-accent/60 bg-accentSoft px-4 py-2 text-[10px] uppercase tracking-[0.35em] text-accent"
          >
            Approve
          </button>
        </div>
      </div>
    </div>
  );
};
