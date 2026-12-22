"use client";

import { useEffect, useRef, useState } from "react";
import { Check, Copy } from "lucide-react";
import { DiffPayload } from "@/lib/types";

interface DiffViewerProps {
  diff: DiffPayload | null;
}

function severityBadge(sev: string): string {
  switch (sev) {
    case "CRITICAL":
      return "bg-rose-50 text-rose-700 border-rose-200";
    case "HIGH":
      return "bg-amber-50 text-amber-800 border-amber-200";
    case "MEDIUM":
      return "bg-blue-50 text-brand border-blue-200";
    default:
      return "bg-slate-100 text-slate-600 border-slate-200";
  }
}

export function DiffViewer({ diff }: DiffViewerProps) {
  const [copied, setCopied] = useState(false);
  const copyTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    return () => {
      if (copyTimerRef.current) {
        clearTimeout(copyTimerRef.current);
      }
    };
  }, []);

  if (!diff) {
    return (
      <div className="px-6 py-14 text-center">
        <p className="text-sm font-medium text-slate-700">No assessment results yet</p>
        <p className="mt-1 text-xs text-slate-500">
          Select a sample or paste ABAP / SQL source above, then run an assessment to compare revisions.
        </p>
      </div>
    );
  }

  const legacyLines = diff.legacy_code.split("\n");
  const cleanLines = diff.modernized_code.split("\n");
  const violationLineSet = new Set(diff.findings.map((f) => f.line_number));

  const copyModernized = async () => {
    try {
      await navigator.clipboard.writeText(diff.modernized_code);
      setCopied(true);
      if (copyTimerRef.current) {
        clearTimeout(copyTimerRef.current);
      }
      copyTimerRef.current = setTimeout(() => setCopied(false), 1600);
    } catch {
      // Clipboard API may be unavailable in restricted contexts
    }
  };

  return (
    <div className="divide-y divide-slate-200 animate-fade-settle">
      {/* Concise Change Summary */}
      <div className="px-4 py-3.5 bg-slate-50/50 space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold text-slate-800">Revision Summary</span>
          <span className="text-[11px] text-slate-500">{diff.provider_used}</span>
        </div>
        <p className="text-xs text-slate-600 leading-relaxed max-w-4xl">{diff.rationale}</p>
        {diff.key_changes.length > 0 && (
          <ul className="flex flex-wrap gap-x-5 gap-y-1.5 pt-0.5">
            {diff.key_changes.map((chg, idx) => (
              <li
                key={idx}
                className="text-[11.5px] text-slate-700 flex items-start gap-1.5"
              >
                <span className="text-emerald-600 font-semibold leading-4">+</span>
                <span>{chg}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Spaced Side-by-Side Diff */}
      <div className="p-4 bg-slate-50/40 grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="min-w-0 flex flex-col rounded-lg border border-slate-200 bg-white overflow-hidden">
          <div className="px-4 py-2 bg-slate-50/80 border-b border-slate-200 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-[11.5px] font-medium text-slate-700">
              <span className="w-1.5 h-1.5 rounded-full bg-rose-500 shrink-0" />
              <span>Current Source</span>
              <span className="font-mono text-[11px] text-slate-500 tabular-nums">
                Score {diff.clean_core_before} · Level {diff.clean_core_level_before}
              </span>
            </div>
            <span className="text-[11px] font-mono text-slate-400 tabular-nums">
              {legacyLines.length} lines
            </span>
          </div>
          <div className="overflow-auto max-h-[380px] custom-scrollbar font-mono text-[11.5px] leading-[1.6] bg-white py-2">
            {legacyLines.map((line, i) => {
              const ln = i + 1;
              const isViol = violationLineSet.has(ln);
              return (
                <div
                  key={ln}
                  className={`flex min-w-max ${
                    isViol ? "bg-rose-50/80" : "hover:bg-slate-50/60"
                  }`}
                >
                  <span
                    className={`w-10 shrink-0 select-none text-right pr-2.5 pl-2 tabular-nums border-l-2 ${
                      isViol
                        ? "border-l-rose-400 text-rose-500"
                        : "border-l-transparent text-slate-400"
                    }`}
                  >
                    {ln}
                  </span>
                  <span
                    className={`whitespace-pre pr-4 ${
                      isViol ? "text-rose-950" : "text-slate-700"
                    }`}
                  >
                    {line || " "}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="min-w-0 flex flex-col rounded-lg border border-slate-200 bg-white overflow-hidden">
          <div className="px-4 py-2 bg-slate-50/80 border-b border-slate-200 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-[11.5px] font-medium text-slate-700">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 shrink-0" />
              <span>Target Revision</span>
              <span className="font-mono text-[11px] text-emerald-700 tabular-nums">
                Score {diff.clean_core_after} · Level {diff.clean_core_level_after}
              </span>
            </div>
            <button
              type="button"
              onClick={() => void copyModernized()}
              aria-label={copied ? "Target code copied" : "Copy target code"}
              className="inline-flex w-[66px] items-center justify-center gap-1 rounded border border-slate-200 bg-white hover:bg-slate-50 px-2 py-0.5 text-[11px] font-medium text-slate-600 transition-colors"
            >
              {copied ? (
                <>
                  <Check className="w-3 h-3 text-emerald-600 shrink-0" />
                  <span className="text-emerald-700">Copied</span>
                </>
              ) : (
                <>
                  <Copy className="w-3 h-3 shrink-0" />
                  <span>Copy</span>
                </>
              )}
            </button>
          </div>
          <div className="overflow-auto max-h-[380px] custom-scrollbar font-mono text-[11.5px] leading-[1.6] bg-white py-2">
            {cleanLines.map((line, i) => {
              const ln = i + 1;
              const isC1Highlight =
                /\b(I_|CL_ABAP_CONTEXT_INFO|MODIFY ENTITIES|AUTHORITY-CHECK|PACKAGE SIZE|IF_OO_ADT_CLASSRUN)\b/i.test(
                  line
                );
              return (
                <div
                  key={ln}
                  className={`flex min-w-max ${
                    isC1Highlight ? "bg-emerald-50/70" : "hover:bg-slate-50/60"
                  }`}
                >
                  <span
                    className={`w-10 shrink-0 select-none text-right pr-2.5 pl-2 tabular-nums border-l-2 ${
                      isC1Highlight
                        ? "border-l-emerald-500 text-emerald-600"
                        : "border-l-transparent text-slate-400"
                    }`}
                  >
                    {ln}
                  </span>
                  <span
                    className={`whitespace-pre pr-4 ${
                      isC1Highlight ? "text-emerald-950" : "text-slate-800"
                    }`}
                  >
                    {line || " "}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Flat Hairline Findings Table */}
      <div className="bg-white">
        <div className="px-4 py-2.5 bg-slate-50/60 border-b border-slate-100 flex items-center justify-between gap-2">
          <span className="text-xs font-semibold text-slate-800">
            Inspection Findings
          </span>
          <span className="text-[11px] font-mono text-slate-500 tabular-nums">
            {diff.findings.length} {diff.findings.length === 1 ? "issue" : "issues"}
          </span>
        </div>

        {diff.findings.length === 0 ? (
          <div className="px-4 py-4 text-xs text-emerald-700 font-medium">
            No compliance issues detected.
          </div>
        ) : (
          <div className="overflow-x-auto custom-scrollbar">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-100 text-[10.5px] font-medium uppercase tracking-wider text-slate-400">
                  <th className="py-2 px-4 w-16">Line</th>
                  <th className="py-2 px-3 w-24">Severity</th>
                  <th className="py-2 px-3">Issue &amp; Remediation</th>
                  <th className="py-2 px-4 w-56">Reference</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {diff.findings.map((f, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/60 transition-colors align-top">
                    <td className="py-2.5 px-4 font-mono text-[11.5px] text-slate-500 tabular-nums">
                      L{f.line_number}
                    </td>
                    <td className="py-2.5 px-3">
                      <span
                        className={`inline-block text-[10px] px-1.5 py-0.5 rounded border font-semibold ${severityBadge(
                          f.severity
                        )}`}
                      >
                        {f.severity}
                      </span>
                    </td>
                    <td className="py-2.5 px-3">
                      <div className="font-medium text-slate-900">{f.title}</div>
                      <div className="text-[11.5px] text-slate-500 mt-0.5">{f.remediation}</div>
                    </td>
                    <td className="py-2.5 px-4 font-mono text-[11px] text-slate-600">
                      {f.sap_note ? (
                        <div>
                          <div className="text-brand">Note {f.sap_note}</div>
                          {f.target_api && (
                            <div className="text-slate-500 truncate max-w-[200px]" title={f.target_api}>
                              {f.target_api}
                            </div>
                          )}
                        </div>
                      ) : (
                        <span className="text-slate-400">—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Referenced Simplification Notes */}
      {diff.rag_hits.length > 0 && (
        <div className="px-4 py-3 bg-slate-50/40">
          <div className="flex flex-wrap items-center gap-2 text-[11.5px]">
            <span className="font-semibold text-slate-700 mr-1">Referenced SAP Notes:</span>
            {diff.rag_hits.map((hit) => (
              <span
                key={hit.doc_id}
                title={`${hit.title} — ${hit.target_api} (${hit.clean_core_level})`}
                className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-2 py-0.5 text-[11px] text-slate-700"
              >
                <span className="font-mono font-medium text-brand">{hit.sap_note}</span>
                <span className="text-slate-500 truncate max-w-[200px]">{hit.title}</span>
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
