"use client";

import { CheckCircle2, Wrench } from "lucide-react";
import { BasisTriageResult } from "@/lib/types";

interface BasisTriagePanelProps {
  triage: BasisTriageResult | null | undefined;
  hasBasisLogs?: boolean;
}

export function BasisTriagePanel({ triage, hasBasisLogs = true }: BasisTriagePanelProps) {
  if (!triage || !triage.incident_detected) {
    return (
      <div className="px-6 py-14 text-center">
        {hasBasisLogs ? (
          <>
            <p className="text-sm font-medium text-slate-700">No production incident detected</p>
            <p className="mt-1 text-xs text-slate-500">
              No ST22 short dump, SM21 system log alert, or work-process trace issue was found in the provided logs.
            </p>
          </>
        ) : (
          <>
            <p className="text-sm font-medium text-slate-700">No Basis logs provided</p>
            <p className="mt-1 text-xs text-slate-500">
              Paste ST22 short dump, SM21 system log, or dev_w* trace output under Edit Source → Basis Logs to run incident diagnostics.
            </p>
          </>
        )}
      </div>
    );
  }

  return (
    <div className="rounded-lg border border-slate-200 bg-white divide-y divide-slate-200 overflow-hidden">
      {/* Hairline 4-Column Metric Strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 divide-y md:divide-y-0 divide-x divide-slate-200 bg-slate-50/50">
        <div className="px-4 py-3">
          <div className="text-[11px] font-medium text-slate-500">Primary ST22 Dump</div>
          <div className="mt-1 text-xs font-mono font-semibold text-rose-700 break-all">
            {triage.primary_dump ?? "NONE"}
          </div>
        </div>
        <div className="px-4 py-3">
          <div className="text-[11px] font-medium text-slate-500">Program / User</div>
          <div className="mt-1 text-xs font-mono font-semibold text-slate-900">
            {triage.culprit_program ?? "N/A"} · {triage.culprit_user ?? "N/A"}
          </div>
        </div>
        <div className="px-4 py-3">
          <div className="text-[11px] font-medium text-slate-500">Memory Utilization</div>
          <div className="mt-1 text-xs font-mono font-semibold text-slate-900 tabular-nums">
            {(triage.telemetry.memory_ratio * 100).toFixed(1)}%{" "}
            <span className="text-slate-500 font-normal">
              ({triage.telemetry.error_burst_rate}/min)
            </span>
          </div>
        </div>
        <div className="px-4 py-3">
          <div className="text-[11px] font-medium text-slate-500">Locks / RFC Timeouts</div>
          <div className="mt-1 text-xs font-mono font-semibold text-slate-900 tabular-nums">
            {triage.telemetry.lock_wait_events} locks · {triage.telemetry.rfc_timeout_count} timeouts
          </div>
        </div>
      </div>

      {/* Incident Sequence */}
      <div className="p-5 space-y-3.5">
        <h3 className="text-xs font-semibold text-slate-900">Incident Sequence</h3>
        <ol className="relative space-y-3.5">
          <span
            aria-hidden="true"
            className="absolute left-[5px] top-2 bottom-2 w-px bg-slate-200"
          />
          {triage.root_cause_chain.map((step, i) => (
            <li key={i} className="relative pl-5">
              <span
                aria-hidden="true"
                className="absolute left-0 top-1.5 w-[11px] h-[11px] rounded-full bg-rose-500 ring-[3px] ring-white"
              />
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono text-[10.5px] font-semibold text-slate-700 bg-slate-100 border border-slate-200 rounded px-1.5 py-0.5">
                  {step.source} · {step.stage}
                </span>
                {step.sap_note && (
                  <span className="font-mono text-[10.5px] text-brand font-medium">
                    SAP Note {step.sap_note}
                  </span>
                )}
              </div>
              <div className="text-xs font-medium text-slate-900 mt-1">{step.signature}</div>
              <p className="text-xs text-slate-600 mt-0.5 leading-relaxed">{step.explanation}</p>
            </li>
          ))}
        </ol>
      </div>

      {/* Two-Column Actions */}
      <div className="grid grid-cols-1 md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-slate-200 bg-slate-50/40">
        <div className="p-5 space-y-2.5">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-900">
            <Wrench className="w-3.5 h-3.5 text-amber-600" />
            <span>Immediate Basis Actions (RZ10 / ENSA2 / SM12)</span>
          </div>
          <ul className="space-y-2 text-xs text-slate-700">
            {triage.basis_mitigations.map((m, idx) => (
              <li key={idx} className="flex items-start gap-2 leading-relaxed">
                <span className="mt-1.5 w-1 h-1 rounded-full bg-amber-500 shrink-0" />
                <span>{m}</span>
              </li>
            ))}
          </ul>
        </div>
        <div className="p-5 space-y-2.5">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-900">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
            <span>Permanent ABAP Remediation</span>
          </div>
          <ul className="space-y-2 text-xs text-slate-700">
            {triage.abap_permanent_fixes.map((m, idx) => (
              <li key={idx} className="flex items-start gap-2 leading-relaxed">
                <span className="mt-1.5 w-1 h-1 rounded-full bg-emerald-500 shrink-0" />
                <span>{m}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
