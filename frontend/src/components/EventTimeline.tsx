import type { RuntimeEvent } from "../types/event";

type EventTimelineProps = {
  events: RuntimeEvent[];
  agentState: string;
};

const eventColor = (event: string) => {
  if (event.includes("tool")) return "border-warning/40 text-warning";
  if (event.includes("error")) return "border-danger/50 text-danger";
  if (event.includes("agent.state")) return "border-accent/40 text-accent";
  return "border-white/10 text-muted";
};

export const EventTimeline = ({ events, agentState }: EventTimelineProps) => {
  return (
    <div className="glass-panel rounded-[28px] p-5">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <p className="text-[11px] uppercase tracking-[0.4em] text-muted">Event Feed</p>
          <h3 className="font-display text-2xl text-text">Runtime Signals</h3>
        </div>
        <div className="rounded-full border border-line/70 px-3 py-1 text-[10px] uppercase tracking-[0.35em] text-muted">
          {agentState}
        </div>
      </div>
      <div className="scrollbar-slim max-h-[380px] space-y-3 overflow-y-auto pr-2">
        {events.length === 0 ? (
          <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-[10px] uppercase tracking-[0.35em] text-muted">
            Awaiting events
          </div>
        ) : (
          events
            .slice()
            .reverse()
            .map((event, index) => (
              <div
                key={`${event.event}-${index}`}
                className={`rounded-2xl border px-3 py-2 text-xs ${eventColor(event.event)}`}
              >
                <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.35em] text-muted/70">
                  <span>{event.event}</span>
                  <span>{new Date().toLocaleTimeString()}</span>
                </div>
                <pre className="mt-2 whitespace-pre-wrap text-[11px] leading-5 text-text/90">
                  {JSON.stringify(event.data, null, 2)}
                </pre>
              </div>
            ))
        )}
      </div>
    </div>
  );
};
