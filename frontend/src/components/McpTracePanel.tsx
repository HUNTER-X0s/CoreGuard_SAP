"use client";

import { ActivityEventItem } from "@/lib/types";

interface McpTracePanelProps {
  events: ActivityEventItem[];
  isRunning: boolean;
}

function dotColor(kind: ActivityEventItem["kind"]): string {
  switch (kind) {
    case "scan":
      return "bg-brand";
    case "risk":
      return "bg-indigo-500";
    case "done":
    case "check":
      return "bg-emerald-500";
    case "approval":
      return "bg-amber-500";
    case "error":
      return "bg-rose-500";
    default:
      return "bg-slate-400";
  }
}

export function McpTracePanel({ events, isRunning }: McpTracePanelProps) {
  return (
    <aside
      aria-label="Assessment activity"
      className="rounded-lg border border-slate-200 bg-white overflow-hidden"
    >
      <div className="px-4 py-2.5 border-b border-slate-200 bg-slate-50/70 flex items-center justify-between gap-2">
        <h2 className="text-xs font-semibold text-slate-800">Activity</h2>
        <div className="min-w-[68px] flex justify-end shrink-0">
          {isRunning ? (
            <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-brand">
              <span className="w-1.5 h-1.5 rounded-full bg-brand animate-pulse" />
              Running
            </span>
          ) : events.length > 0 ? (
            <span className="text-[11px] font-mono text-slate-500 tabular-nums whitespace-nowrap">
              {events.length} {events.length === 1 ? "step" : "steps"}
            </span>
          ) : (
            <span className="text-[11px] text-slate-400">Idle</span>
          )}
        </div>
      </div>

      <div
        className={`p-4 max-h-[680px] overflow-y-auto custom-scrollbar transition-opacity duration-150 ${
          isRunning && events.length > 0 ? "opacity-60" : "opacity-100"
        }`}
      >
        {events.length === 0 ? (
          <p className="text-xs text-slate-500 leading-relaxed py-4 text-center">
            Inspection checks, diagnostics, and approval events will appear here when an assessment runs.
          </p>
        ) : (
          <ol className="relative space-y-4">
            <span
              aria-hidden="true"
              className="absolute left-[5px] top-2 bottom-2 w-px bg-slate-200"
            />
            {events.map((ev) => (
              <li key={ev.id} className="relative pl-5">
                <span
                  aria-hidden="true"
                  className={`absolute left-0 top-1.5 w-[11px] h-[11px] rounded-full ring-[3px] ring-white ${dotColor(
                    ev.kind
                  )}`}
                />
                <div className="flex items-baseline justify-between gap-2">
                  <span className="text-[10.5px] font-semibold uppercase tracking-wide text-slate-500">
                    {ev.label}
                  </span>
                  {ev.durationMs !== undefined && (
                    <span className="text-[10.5px] font-mono text-slate-400 tabular-nums shrink-0">
                      {ev.durationMs} ms
                    </span>
                  )}
                </div>
                <div className="text-xs font-medium text-slate-900 mt-0.5 leading-snug">
                  {ev.title}
                </div>
                <p className="text-[11.5px] text-slate-500 mt-0.5 leading-snug">
                  {ev.detail}
                </p>
              </li>
            ))}
          </ol>
        )}
      </div>
    </aside>
  );
}
