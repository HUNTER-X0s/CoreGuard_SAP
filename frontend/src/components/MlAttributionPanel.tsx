"use client";

import { MLPredictionResult } from "@/lib/types";

interface MlAttributionPanelProps {
  mlPrediction: MLPredictionResult | null;
}

export function MlAttributionPanel({ mlPrediction }: MlAttributionPanelProps) {
  if (!mlPrediction) {
    return (
      <div className="px-6 py-14 text-center">
        <p className="text-sm font-medium text-slate-700">No risk analysis available</p>
        <p className="mt-1 text-xs text-slate-500">
          Run an assessment from the Workspace to inspect risk drivers, severity breakdown, and effort estimates.
        </p>
      </div>
    );
  }

  const maxContrib = Math.max(
    ...mlPrediction.feature_attributions.map((f) => f.contribution_score),
    0.05
  );

  return (
    <div className="rounded-lg border border-slate-200 bg-white divide-y lg:divide-y-0 lg:divide-x divide-slate-200 grid grid-cols-1 lg:grid-cols-12 overflow-hidden">
      {/* Left: Risk Drivers */}
      <div className="lg:col-span-8 p-5 space-y-4">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="text-xs font-semibold text-slate-900">Primary Risk Drivers</h3>
          <span className="text-[11px] text-slate-500">Relative contribution to change risk</span>
        </div>

        <div className="space-y-3.5">
          {mlPrediction.feature_attributions.map((attr) => {
            const pct = Math.max(4, Math.round((attr.contribution_score / maxContrib) * 100));
            return (
              <div key={attr.feature} className="space-y-1.5">
                <div className="flex items-baseline justify-between gap-2 text-xs">
                  <span className="font-medium text-slate-800">{attr.label}</span>
                  <span className="font-mono text-[11px] text-slate-500 tabular-nums whitespace-nowrap">
                    Value {attr.value} · {(attr.importance * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-brand transition-[width] duration-300"
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Right: Classification & Calibration */}
      <div className="lg:col-span-4 divide-y divide-slate-200 bg-slate-50/40">
        <div className="p-5 space-y-3">
          <h3 className="text-xs font-semibold text-slate-900">Risk Classification</h3>
          <div className="space-y-2.5">
            {["CRITICAL", "HIGH", "MEDIUM", "LOW"].map((tier) => {
              const prob = mlPrediction.risk_probabilities[tier] ?? 0;
              const pct = Math.round(prob * 100);
              const barColor =
                tier === "CRITICAL"
                  ? "bg-rose-500"
                  : tier === "HIGH"
                    ? "bg-amber-500"
                    : tier === "MEDIUM"
                      ? "bg-brand"
                      : "bg-emerald-500";
              return (
                <div key={tier} className="text-xs space-y-1">
                  <div className="flex justify-between">
                    <span className="text-[11px] font-medium text-slate-600">{tier}</span>
                    <span className="font-mono text-[11px] font-semibold text-slate-900 tabular-nums">
                      {pct}%
                    </span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-200/70 overflow-hidden">
                    <div className={`h-full ${barColor} rounded-full`} style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="p-5 space-y-2.5 text-xs">
          <h3 className="text-xs font-semibold text-slate-900 mb-3">Effort &amp; Calibration</h3>
          <div className="flex justify-between text-slate-600">
            <span>Classification accuracy</span>
            <span className="font-mono font-medium text-emerald-700 tabular-nums">
              {(Number(mlPrediction.holdout_metrics.accuracy ?? 0) * 100).toFixed(1)}%
            </span>
          </div>
          <div className="flex justify-between text-slate-600">
            <span>Manual estimate</span>
            <span className="font-mono font-medium text-slate-900 tabular-nums">
              {mlPrediction.predicted_remediation_hours} hrs
            </span>
          </div>
          <div className="flex justify-between text-slate-600">
            <span>Estimated savings</span>
            <span className="font-mono font-medium text-brand tabular-nums">
              {mlPrediction.estimated_hours_saved} hrs
            </span>
          </div>
          <div className="flex justify-between text-slate-600">
            <span>Average variance</span>
            <span className="font-mono font-medium text-slate-700 tabular-nums">
              ±{String(mlPrediction.holdout_metrics.mae_hours ?? "1.6")} hrs
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
