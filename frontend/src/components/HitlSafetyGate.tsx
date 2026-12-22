"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, ArrowRight, CheckCircle2, Lock, XCircle } from "lucide-react";
import { ApprovalGatePayload, AuthenticatedUser, TransportStageResponse } from "@/lib/types";

interface HitlSafetyGateProps {
  gate: ApprovalGatePayload | null;
  currentUser: AuthenticatedUser;
  targetPackage: string;
  disabled?: boolean;
  onDecisionCompleted: (result: TransportStageResponse) => void;
  onOpenLedger?: () => void;
  submitDecision: (params: {
    approval_token: string;
    approved_by: string;
    target_package: string;
    human_approved: boolean;
    decision: "APPROVE" | "REJECT";
    notes: string;
  }) => Promise<TransportStageResponse>;
}

export function HitlSafetyGate({
  gate,
  currentUser,
  targetPackage,
  disabled = false,
  onDecisionCompleted,
  onOpenLedger,
  submitDecision,
}: HitlSafetyGateProps) {
  const [notes, setNotes] = useState("Reviewed target C1 API mappings and approved for staging.");
  const [submitting, setSubmitting] = useState(false);
  const [outcome, setOutcome] = useState<TransportStageResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    setOutcome(null);
    setErrorMsg(null);
    setSubmitting(false);
  }, [gate?.approval_token]);

  if (!gate) {
    return null;
  }

  const displayRef = gate.approval_token.replace(/^HITL-/, "CR-");
  const verifiedIdentity = `${currentUser.full_name} (${currentUser.role})`;

  const handleAction = async (decision: "APPROVE" | "REJECT") => {
    setSubmitting(true);
    setErrorMsg(null);
    try {
      const res = await submitDecision({
        approval_token: gate.approval_token,
        approved_by: verifiedIdentity,
        target_package: targetPackage || gate.target_package,
        human_approved: decision === "APPROVE",
        decision,
        notes,
      });
      setOutcome(res);
      onDecisionCompleted(res);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not record change decision.");
    } finally {
      setSubmitting(false);
    }
  };

  const isConsumed = outcome && (outcome.status === "STAGED" || outcome.status === "REJECTED");

  const accentBorder = isConsumed
    ? outcome.status === "STAGED"
      ? "border-l-emerald-600"
      : "border-l-rose-500"
    : "border-l-amber-500";

  return (
    <section
      aria-label="Change Approval"
      className={`rounded-lg border border-slate-200 border-l-[3px] ${accentBorder} bg-white px-4 py-3.5 space-y-3 transition-opacity duration-150 animate-fade-settle ${
        disabled ? "opacity-60 pointer-events-none" : "opacity-100"
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          {isConsumed ? (
            outcome.status === "STAGED" ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            ) : (
              <XCircle className="w-4 h-4 text-rose-600 shrink-0" />
            )
          ) : (
            <Lock className="w-4 h-4 text-amber-600 shrink-0" />
          )}
          <h3 className="text-[13px] font-semibold text-slate-900">Change Approval</h3>
          <span className="font-mono text-[11px] text-slate-500 px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200">
            {displayRef}
          </span>
        </div>

        <span
          className={`text-[11px] px-2 py-0.5 rounded-full border font-medium ${
            isConsumed
              ? outcome.status === "STAGED"
                ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                : "bg-rose-50 text-rose-700 border-rose-200"
              : gate.requires_senior_review
                ? "bg-amber-50 text-amber-800 border-amber-200"
                : "bg-slate-50 text-slate-700 border-slate-200"
          }`}
        >
          {isConsumed
            ? outcome.status === "STAGED"
              ? "Transport Staged"
              : "Rejected"
            : gate.requires_senior_review
              ? "Senior Review Required"
              : "Ready for Sign-Off"}
        </span>
      </div>

      {gate.injection_warning && (
        <div className="rounded-md border border-rose-200 bg-rose-50/80 px-3 py-2 text-xs text-rose-800 flex items-center gap-2">
          <AlertTriangle className="w-3.5 h-3.5 text-rose-600 shrink-0" />
          <span>
            Restricted directive detected in source comments. Senior architect sign-off required before staging.
          </span>
        </div>
      )}

      {!isConsumed ? (
        <>
          <p className="text-xs text-slate-600">{gate.message}</p>
          <div className="grid grid-cols-1 md:grid-cols-12 gap-2.5 items-end pt-0.5">
            <div className="md:col-span-3 min-w-0">
              <div className="text-[11px] font-medium text-slate-500 mb-1">Signing as</div>
              <div className="h-8 flex items-center gap-2 rounded-md bg-slate-50 border border-slate-200 px-2.5 text-xs text-slate-800">
                <span className="w-4 h-4 rounded-full bg-brand text-white text-[9px] font-semibold flex items-center justify-center shrink-0">
                  {currentUser.initials}
                </span>
                <span className="truncate font-medium">{currentUser.full_name}</span>
              </div>
            </div>
            <div className="md:col-span-5">
              <label htmlFor="cg-release-notes" className="block text-[11px] font-medium text-slate-500 mb-1">
                Release notes
              </label>
              <input
                id="cg-release-notes"
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="w-full h-8 rounded-md bg-white border border-slate-300 px-2.5 text-xs text-slate-900 focus:outline-none focus:border-brand focus:ring-2 focus:ring-blue-500/15"
              />
            </div>
            <div className="md:col-span-4 flex items-center gap-2">
              <button
                type="button"
                disabled={submitting}
                onClick={() => void handleAction("APPROVE")}
                className="flex-1 h-8 inline-flex items-center justify-center rounded-md bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 px-3 text-xs font-medium text-white transition-colors whitespace-nowrap"
              >
                {submitting ? "Staging..." : "Approve & Stage"}
              </button>
              <button
                type="button"
                disabled={submitting}
                onClick={() => void handleAction("REJECT")}
                className="h-8 inline-flex items-center justify-center rounded-md bg-white hover:bg-rose-50 border border-slate-300 hover:border-rose-300 px-3 text-xs font-medium text-slate-700 hover:text-rose-700 transition-colors"
              >
                Reject
              </button>
            </div>
          </div>
        </>
      ) : (
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <span className="text-slate-700">{outcome.message}</span>
          <div className="flex items-center gap-3 shrink-0">
            {outcome.entry_hash && (
              <span className="font-mono text-[11px] text-slate-500 tabular-nums">
                Digest: {outcome.entry_hash.slice(0, 12)}
              </span>
            )}
            {onOpenLedger && (
              <button
                type="button"
                onClick={onOpenLedger}
                className="inline-flex items-center gap-1 text-xs font-medium text-brand hover:text-brand-hover transition-colors"
              >
                <span>View in Ledger</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        </div>
      )}

      {errorMsg && (
        <p role="alert" className="text-xs text-rose-700 font-medium">
          {errorMsg}
        </p>
      )}
    </section>
  );
}
