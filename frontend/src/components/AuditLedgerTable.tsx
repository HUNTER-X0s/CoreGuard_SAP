"use client";

import { useEffect, useRef, useState } from "react";
import {
  Check,
  CheckCircle2,
  Copy,
  Database,
  Loader2,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { LedgerEntry, LedgerVerificationResult } from "@/lib/types";

export type LedgerVerifyState = "idle" | "checking" | "verified";

interface AuditLedgerTableProps {
  entries: LedgerEntry[];
  verification: LedgerVerificationResult | null;
  onVerify: () => void;
  verifyState: LedgerVerifyState;
  verifyError: string | null;
}

export function AuditLedgerTable({
  entries,
  verification,
  onVerify,
  verifyState,
  verifyError,
}: AuditLedgerTableProps) {
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const copyTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    return () => {
      if (copyTimerRef.current) {
        clearTimeout(copyTimerRef.current);
      }
    };
  }, []);

  const handleCopy = async (key: string, value: string) => {
    try {
      await navigator.clipboard.writeText(value);
      setCopiedId(key);
      if (copyTimerRef.current) {
        clearTimeout(copyTimerRef.current);
      }
      copyTimerRef.current = setTimeout(() => {
        setCopiedId((prev) => (prev === key ? null : prev));
      }, 1500);
    } catch {
      // Clipboard API may be unavailable in restricted contexts
    }
  };

  const checkedTime = verification?.checked_at
    ? new Date(verification.checked_at).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false,
      })
    : null;

  const isChecking = verifyState === "checking";
  const isVerifiedFeedback = verifyState === "verified";

  return (
    <section
      aria-label="Transport Ledger"
      className="rounded-lg border border-slate-200 bg-white overflow-hidden"
    >
      <div className="px-4 py-3 bg-slate-50/70 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Database className="w-4 h-4 text-brand" />
          <h3 className="text-sm font-semibold text-slate-900">Transport Ledger</h3>
        </div>
        <div className="flex items-center gap-2">
          {verification && (
            <span
              className={`inline-flex items-center gap-1.5 text-[11px] px-2.5 py-1 rounded-md border font-semibold whitespace-nowrap tabular-nums transition-colors duration-200 ${
                verification.valid
                  ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                  : "bg-rose-50 text-rose-700 border-rose-200"
              }`}
            >
              {verification.valid ? (
                <ShieldCheck className="w-3.5 h-3.5 shrink-0" />
              ) : (
                <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
              )}
              <span>
                {verification.valid
                  ? `Integrity Verified (${verification.total_entries})`
                  : `Integrity Alert (#${verification.broken_at_id})`}
              </span>
            </span>
          )}
          <button
            type="button"
            disabled={isChecking}
            onClick={onVerify}
            aria-busy={isChecking}
            className={`inline-flex w-[144px] shrink-0 items-center justify-center gap-1.5 text-xs px-3 py-1.5 rounded-lg border font-semibold whitespace-nowrap transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-blue-500/20 ${
              isChecking
                ? "bg-slate-50 border-slate-200 text-slate-500 cursor-wait"
                : isVerifiedFeedback
                  ? "bg-emerald-50 border-emerald-200 text-emerald-700 hover:bg-emerald-100/70"
                  : "bg-white hover:bg-slate-50 border-slate-300 text-slate-700 hover:text-slate-900"
            }`}
          >
            {isChecking ? (
              <>
                <Loader2 className="w-3.5 h-3.5 shrink-0 animate-spin" />
                <span>Verifying...</span>
              </>
            ) : isVerifiedFeedback ? (
              <>
                <Check className="w-3.5 h-3.5 shrink-0" />
                <span>Verified</span>
              </>
            ) : (
              <>
                <RefreshCw className="w-3.5 h-3.5 shrink-0" />
                <span>Verify Integrity</span>
              </>
            )}
          </button>
        </div>
      </div>

      {verifyError && (
        <div
          role="alert"
          className="border-b border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-800 font-medium"
        >
          Verification error: {verifyError}
        </div>
      )}

      {verification && (
        <div
          aria-live="polite"
          className={`border-b px-4 py-2.5 text-xs flex flex-wrap items-center justify-between gap-2 transition-colors duration-200 ${
            verification.valid
              ? "border-slate-200 bg-slate-50/40 text-slate-700"
              : "border-rose-200 bg-rose-50 text-rose-900"
          }`}
        >
          <div className="flex items-center gap-2 min-w-0">
            {verification.valid ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            ) : (
              <ShieldAlert className="w-4 h-4 text-rose-600 shrink-0" />
            )}
            <span className="font-medium">{verification.message}</span>
          </div>
          <div className="flex items-center gap-3 font-mono text-[11px] text-slate-500 tabular-nums">
            {verification.total_entries > 0 && verification.head_hash && (
              <button
                type="button"
                onClick={() => void handleCopy("head", verification.head_hash ?? "")}
                title={`Copy full SHA-256 head digest: ${verification.head_hash}`}
                className="inline-flex items-center gap-1.5 rounded px-1.5 py-0.5 hover:bg-slate-200/70 hover:text-slate-700 transition-colors"
                aria-label={copiedId === "head" ? "Head digest copied" : "Copy head digest"}
              >
                <span>Head: {verification.head_hash.slice(0, 12)}</span>
                {copiedId === "head" ? (
                  <Check className="w-3 h-3 text-emerald-600 shrink-0" />
                ) : (
                  <Copy className="w-3 h-3 shrink-0" />
                )}
              </button>
            )}
            {checkedTime && <span>Checked {checkedTime}</span>}
          </div>
        </div>
      )}

      {entries.length === 0 ? (
        <div className="px-6 py-12 text-center text-xs text-slate-500">
          No transports recorded yet. Complete an assessment and select{" "}
          <span className="font-medium text-slate-800">Approve &amp; Stage</span>{" "}
          to record your first change request.
        </div>
      ) : (
        <div className="overflow-x-auto custom-scrollbar">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/70 text-[10.5px] font-medium uppercase tracking-wider text-slate-500">
                <th className="py-2.5 pl-4 pr-3">Transport</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3">Assessment</th>
                <th className="py-2.5 px-3">Score</th>
                <th className="py-2.5 px-3">Saved</th>
                <th className="py-2.5 px-3">Signed By</th>
                <th className="py-2.5 pl-3 pr-4">SHA-256 Digest</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {entries.map((entry) => {
                const rowKey = `entry-${entry.id}`;
                const copied = copiedId === rowKey;
                return (
                  <tr key={entry.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-2.5 pl-4 pr-3 font-mono font-semibold text-brand whitespace-nowrap">
                      {entry.transport_id}
                    </td>
                    <td className="py-2.5 px-3 whitespace-nowrap">
                      <span
                        className={`text-[10px] px-1.5 py-0.5 rounded border font-semibold ${
                          entry.decision === "APPROVED_STAGED"
                            ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                            : "bg-rose-50 text-rose-700 border-rose-200"
                        }`}
                      >
                        {entry.decision === "APPROVED_STAGED" ? "STAGED" : "REJECTED"}
                      </span>
                    </td>
                    <td
                      className="py-2.5 px-3 text-slate-800 font-medium max-w-[260px] truncate"
                      title={entry.scenario_title}
                    >
                      {entry.scenario_title}
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-700 tabular-nums whitespace-nowrap">
                      {entry.clean_core_before} →{" "}
                      <span className="text-emerald-700 font-semibold">{entry.clean_core_after}</span>
                    </td>
                    <td className="py-2.5 px-3 font-mono font-medium text-emerald-700 tabular-nums whitespace-nowrap">
                      {entry.hours_saved}h
                    </td>
                    <td className="py-2.5 px-3 text-slate-700 whitespace-nowrap">
                      {entry.approved_by}
                    </td>
                    <td className="py-2.5 pl-3 pr-4 whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => void handleCopy(rowKey, entry.entry_hash)}
                        title={`Copy full SHA-256 digest: ${entry.entry_hash}`}
                        className="group inline-flex items-center gap-1.5 rounded px-1.5 py-0.5 -ml-1.5 font-mono text-[11px] text-slate-500 hover:bg-slate-100 hover:text-slate-700 transition-colors"
                        aria-label={copied ? "SHA-256 digest copied" : "Copy SHA-256 digest"}
                      >
                        <span>{entry.entry_hash.slice(0, 16)}...</span>
                        {copied ? (
                          <Check className="w-3 h-3 text-emerald-600 shrink-0" />
                        ) : (
                          <Copy className="w-3 h-3 opacity-0 group-hover:opacity-100 transition-opacity shrink-0" />
                        )}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
