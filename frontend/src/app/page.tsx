"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { PanelRightClose, PanelRightOpen } from "lucide-react";
import { AppSidebar, NAV_ITEMS, NavView } from "@/components/AppSidebar";
import { AuditLedgerTable, LedgerVerifyState } from "@/components/AuditLedgerTable";
import { BasisTriagePanel } from "@/components/BasisTriagePanel";
import { DiffViewer } from "@/components/DiffViewer";
import { GuidanceLibraryPanel } from "@/components/GuidanceLibraryPanel";
import { HitlSafetyGate } from "@/components/HitlSafetyGate";
import { LoginScreen } from "@/components/LoginScreen";
import { McpTracePanel } from "@/components/McpTracePanel";
import { MlAttributionPanel } from "@/components/MlAttributionPanel";
import { SourceEditorPanel } from "@/components/SourceEditorPanel";
import {
  UnauthorizedError,
  fetchCurrentUser,
  fetchGuidance,
  fetchLedger,
  fetchPresets,
  getStoredToken,
  logoutSession,
  setStoredToken,
  streamAnalysis,
  submitTransportDecision,
  verifyLedgerChain,
} from "@/lib/api";
import {
  ActivityEventItem,
  ApprovalGatePayload,
  ArtifactType,
  AuthResponse,
  AuthenticatedUser,
  DiffPayload,
  GuidanceDoc,
  LedgerEntry,
  LedgerVerificationResult,
  MLPredictionResult,
  PresetScenario,
  TransportStageResponse,
} from "@/lib/types";

type WorkspaceTab = "diff" | "risk" | "basis";

function friendlyCheckName(tool: string): {
  label: string;
  title: string;
  kind: ActivityEventItem["kind"];
} {
  if (tool.includes("Verification")) {
    return { label: "VERIFY", title: "Target code verification", kind: "check" };
  }
  switch (tool) {
    case "scan_legacy_abap_sql":
      return { label: "SCAN", title: "ABAP & SQL compliance scan", kind: "scan" };
    case "triage_basis_system_logs":
      return { label: "BASIS", title: "System log diagnostics", kind: "scan" };
    case "predict_migration_and_risk_ml":
      return { label: "RISK", title: "Risk & effort estimate", kind: "risk" };
    case "search_clean_core_rag":
      return { label: "NOTES", title: "SAP Simplification Note lookup", kind: "check" };
    default:
      return { label: "CHECK", title: "Verification step", kind: "check" };
  }
}

const VIEW_HEADERS: Record<NavView, { title: string; subtitle: string }> = {
  workspace: {
    title: "Clean Core Workspace",
    subtitle: "Assess ABAP custom code, compare target revisions, and stage approved transports.",
  },
  incidents: {
    title: "System Incidents",
    subtitle: "Correlate ST22 short dumps, SM21 system logs, and work-process traces.",
  },
  risk: {
    title: "Risk & Effort",
    subtitle: "Review risk drivers, severity classification, and remediation effort estimates.",
  },
  ledger: {
    title: "Transport Ledger",
    subtitle: "Inspect approved and rejected change requests with SHA-256 chain verification.",
  },
  guidance: {
    title: "SAP Guidance",
    subtitle: "Browse S/4HANA simplification items, released API mappings, and Basis runbooks.",
  },
};

export default function CoreGuardApp() {
  const [authReady, setAuthReady] = useState(false);
  const [currentUser, setCurrentUser] = useState<AuthenticatedUser | null>(null);

  const [navView, setNavView] = useState<NavView>("workspace");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [activityOpen, setActivityOpen] = useState(true);
  const [editorExpanded, setEditorExpanded] = useState(true);

  const [presets, setPresets] = useState<PresetScenario[]>([]);
  const [guidanceDocs, setGuidanceDocs] = useState<GuidanceDoc[]>([]);
  const [selectedPresetId, setSelectedPresetId] = useState<string>("sd_pricing_legacy");
  const [scenarioTitle, setScenarioTitle] = useState<string>(
    "SD Pricing & Order Status Legacy Report (ECC -> S/4HANA)"
  );
  const [artifactType, setArtifactType] = useState<ArtifactType>("abap_sql");
  const [abapCode, setAbapCode] = useState<string>("");
  const [basisLogs, setBasisLogs] = useState<string>("");
  const [targetPackage, setTargetPackage] = useState<string>("ZCLEAN_CORE_MOD");

  const [isRunning, setIsRunning] = useState(false);
  const [activityEvents, setActivityEvents] = useState<ActivityEventItem[]>([]);
  const [diff, setDiff] = useState<DiffPayload | null>(null);
  const [mlPrediction, setMlPrediction] = useState<MLPredictionResult | null>(null);
  const [approvalGate, setApprovalGate] = useState<ApprovalGatePayload | null>(null);
  const [stagedStatus, setStagedStatus] = useState<string | null>(null);

  const [ledger, setLedger] = useState<LedgerEntry[]>([]);
  const [verification, setVerification] = useState<LedgerVerificationResult | null>(null);
  const [verifyState, setVerifyState] = useState<LedgerVerifyState>("idle");
  const [verifyError, setVerifyError] = useState<string | null>(null);
  const [workspaceTab, setWorkspaceTab] = useState<WorkspaceTab>("diff");
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const initializedForUserRef = useRef<number | null>(null);
  const verifyTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const verifyInFlightRef = useRef(false);
  const runInFlightRef = useRef(false);

  useEffect(() => {
    return () => {
      if (verifyTimerRef.current) {
        clearTimeout(verifyTimerRef.current);
      }
      if (abortRef.current) {
        abortRef.current.abort();
      }
    };
  }, []);

  const handleAuthFailure = useCallback(() => {
    setStoredToken(null);
    setCurrentUser(null);
    initializedForUserRef.current = null;
  }, []);

  const loadWorkspaceData = useCallback(async () => {
    try {
      const [p, g, l, v] = await Promise.all([
        fetchPresets(),
        fetchGuidance(),
        fetchLedger(),
        verifyLedgerChain(),
      ]);
      setPresets(p);
      setGuidanceDocs(g);
      setLedger(l);
      setVerification(v);
      if (p.length > 0) {
        setSelectedPresetId(p[0].id);
        setScenarioTitle(p[0].title);
        setArtifactType(p[0].artifact_type);
        setAbapCode(p[0].abap_code);
        setBasisLogs(p[0].basis_logs);
      }
      setErrorBanner(null);
    } catch (err) {
      if (err instanceof UnauthorizedError) {
        handleAuthFailure();
        return;
      }
      setErrorBanner("Unable to reach the governance service right now. Please try again.");
    }
  }, [handleAuthFailure]);

  const refreshLedger = useCallback(async () => {
    try {
      const [l, v] = await Promise.all([fetchLedger(), verifyLedgerChain()]);
      setLedger(l);
      setVerification(v);
      setErrorBanner(null);
    } catch (err) {
      if (err instanceof UnauthorizedError) {
        handleAuthFailure();
      }
    }
  }, [handleAuthFailure]);

  useEffect(() => {
    const restore = async () => {
      const existing = getStoredToken();
      if (!existing) {
        setAuthReady(true);
        return;
      }
      try {
        const user = await fetchCurrentUser();
        setCurrentUser(user);
      } catch {
        setStoredToken(null);
        setCurrentUser(null);
      } finally {
        setAuthReady(true);
      }
    };
    void restore();
  }, []);

  useEffect(() => {
    if (currentUser && initializedForUserRef.current !== currentUser.id) {
      initializedForUserRef.current = currentUser.id;
      void loadWorkspaceData();
    }
  }, [currentUser, loadWorkspaceData]);

  const handleAuthenticated = (auth: AuthResponse) => {
    setCurrentUser(auth.user);
    setErrorBanner(null);
  };

  const handleLogout = async () => {
    await logoutSession();
    setCurrentUser(null);
    setDiff(null);
    setMlPrediction(null);
    setApprovalGate(null);
    setStagedStatus(null);
    setActivityEvents([]);
    setEditorExpanded(true);
    if (verifyTimerRef.current) {
      clearTimeout(verifyTimerRef.current);
      verifyTimerRef.current = null;
    }
    setVerifyState("idle");
    setVerifyError(null);
  };

  const selectPreset = (preset: PresetScenario) => {
    setSelectedPresetId(preset.id);
    setScenarioTitle(preset.title);
    setArtifactType(preset.artifact_type);
    setAbapCode(preset.abap_code);
    setBasisLogs(preset.basis_logs);
    setDiff(null);
    setMlPrediction(null);
    setApprovalGate(null);
    setStagedStatus(null);
    setActivityEvents([]);
    setEditorExpanded(true);
    setWorkspaceTab(preset.id === "basis_crash_cascade" ? "basis" : "diff");
  };

  const handleRunAssessment = async () => {
    if (runInFlightRef.current) {
      return;
    }
    if (abortRef.current) {
      abortRef.current.abort();
    }
    const controller = new AbortController();
    abortRef.current = controller;
    runInFlightRef.current = true;

    setIsRunning(true);
    setErrorBanner(null);

    // Buffer incoming SSE events and apply atomically so existing results never collapse/flash
    const nextEvents: ActivityEventItem[] = [];
    let nextMl: MLPredictionResult | null = null;
    let nextDiff: DiffPayload | null = null;
    let nextGate: ApprovalGatePayload | null = null;
    let streamError: string | null = null;
    let seq = 0;

    const pushBuffered = (item: Omit<ActivityEventItem, "id">) => {
      seq += 1;
      nextEvents.push({
        ...item,
        id: `${Date.now()}-${seq}`,
      });
    };

    const minDuration = new Promise<void>((resolve) => {
      setTimeout(resolve, 380);
    });

    try {
      await streamAnalysis(
        {
          scenario_id: selectedPresetId,
          scenario_title: scenarioTitle,
          artifact_type: artifactType,
          abap_code: abapCode,
          basis_logs: basisLogs,
          target_package: targetPackage,
        },
        {
          onThought: (d) =>
            pushBuffered({
              kind: "start",
              label: d.step === 1 ? "START" : "REVISION",
              title: d.title,
              detail: d.detail,
              timestamp: d.timestamp,
            }),
          onDiscovery: () => {
            // Internal check discovery intentionally kept out of business UI
          },
          onToolCall: () => {
            // Display final timed result rows instead of duplicate call/result entries
          },
          onObservation: (d) => {
            const meta = friendlyCheckName(d.tool);
            pushBuffered({
              kind: meta.kind,
              label: meta.label,
              title: meta.title,
              detail: d.summary,
              durationMs: d.latency_ms,
              timestamp: d.timestamp,
            });
          },
          onRiskPrediction: (d) => {
            nextMl = d.payload;
            pushBuffered({
              kind: "risk",
              label: "RISK",
              title: `${d.payload.risk_tier} risk · Est. ${d.payload.estimated_hours_saved} hrs saved`,
              detail: `Top factor: ${d.payload.feature_attributions[0]?.label ?? "Code complexity"}`,
              durationMs: d.latency_ms,
              timestamp: d.timestamp,
            });
          },
          onDiffReady: (d) => {
            nextDiff = d;
          },
          onAwaitingApproval: (d) => {
            nextGate = d;
            pushBuffered({
              kind: "approval",
              label: "APPROVAL",
              title: d.requires_senior_review ? "Senior review required" : "Ready for sign-off",
              detail: d.message,
              timestamp: new Date().toISOString(),
            });
          },
          onCompleted: () => {
            // Final commit happens below after smooth minimum indicator duration
          },
          onError: (msg) => {
            streamError = msg;
            pushBuffered({
              kind: "error",
              label: "ERROR",
              title: "Assessment stopped",
              detail: msg,
              timestamp: new Date().toISOString(),
            });
          },
        },
        controller.signal
      );

      if (controller.signal.aborted) {
        return;
      }

      if (streamError) {
        setErrorBanner(streamError);
        if (nextEvents.length > 0) {
          setActivityEvents(nextEvents);
        }
        return;
      }

      await minDuration;
      if (controller.signal.aborted) {
        return;
      }

      const resolvedDiff = nextDiff as DiffPayload | null;
      setActivityEvents(nextEvents);
      if (nextMl) {
        setMlPrediction(nextMl);
      }
      if (resolvedDiff) {
        setDiff(resolvedDiff);
        setEditorExpanded(false);
        if (resolvedDiff.basis_triage?.incident_detected && selectedPresetId === "basis_crash_cascade") {
          setWorkspaceTab("basis");
        }
      }
      if (nextGate) {
        setApprovalGate(nextGate);
      }
      setStagedStatus(null);
      void refreshLedger();
    } catch (err) {
      if (err instanceof UnauthorizedError) {
        handleAuthFailure();
        return;
      }
      if ((err as Error).name !== "AbortError") {
        setErrorBanner("Assessment could not be completed. Please try again.");
      }
    } finally {
      runInFlightRef.current = false;
      setIsRunning(false);
    }
  };

  const handleDecisionCompleted = (res: TransportStageResponse) => {
    setStagedStatus(res.status);
    setActivityEvents((prev) => [
      ...prev,
      {
        id: `${Date.now()}-decision`,
        kind: res.status === "STAGED" ? "done" : "error",
        label: res.status === "STAGED" ? "STAGED" : "REJECTED",
        title: `${res.transport_id ?? "Decision"} recorded`,
        detail: res.message,
        timestamp: res.created_at,
      },
    ]);
    void refreshLedger();
  };

  const handleVerifyChain = async () => {
    if (verifyInFlightRef.current) {
      return;
    }
    if (verifyTimerRef.current) {
      clearTimeout(verifyTimerRef.current);
      verifyTimerRef.current = null;
    }
    verifyInFlightRef.current = true;
    setVerifyState("checking");
    setVerifyError(null);
    try {
      const minDuration = new Promise<void>((resolve) => {
        setTimeout(resolve, 450);
      });
      const [v, l] = await Promise.all([verifyLedgerChain(), fetchLedger(), minDuration]);
      setVerification(v);
      setLedger(l);
      if (v.valid) {
        setVerifyState("verified");
        verifyTimerRef.current = setTimeout(() => {
          setVerifyState("idle");
          verifyTimerRef.current = null;
        }, 2200);
      } else {
        setVerifyState("idle");
      }
    } catch (err) {
      if (err instanceof UnauthorizedError) {
        setVerifyState("idle");
        handleAuthFailure();
        return;
      }
      setVerifyState("idle");
      setVerifyError(err instanceof Error ? err.message : "Integrity verification failed.");
    } finally {
      verifyInFlightRef.current = false;
    }
  };

  if (!authReady) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#f7f8fa] text-xs text-slate-500">
        Loading workspace...
      </div>
    );
  }

  if (!currentUser) {
    return <LoginScreen onAuthenticated={handleAuthenticated} />;
  }

  const headerMeta = VIEW_HEADERS[navView];
  const hasIncident = Boolean(diff?.basis_triage?.incident_detected);

  return (
    <div className="min-h-screen flex bg-[#f7f8fa]">
      <AppSidebar
        navView={navView}
        onSelectView={setNavView}
        collapsed={sidebarCollapsed}
        onToggleCollapsed={setSidebarCollapsed}
        currentUser={currentUser}
        ledgerCount={ledger.length}
        onLogout={() => void handleLogout()}
      />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Minimal Sticky Top Bar */}
        <header className="sticky top-0 z-20 h-14 bg-white border-b border-slate-200 px-5 lg:px-6 flex items-center justify-between gap-3">
          <div className="flex items-baseline gap-3 min-w-0">
            <h1 className="text-sm font-semibold text-slate-900 tracking-tight truncate">
              {headerMeta.title}
            </h1>
            <span className="hidden lg:inline text-xs text-slate-500 truncate">
              {headerMeta.subtitle}
            </span>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {navView === "workspace" && (
              <button
                type="button"
                onClick={() => setActivityOpen((prev) => !prev)}
                title={activityOpen ? "Hide activity panel" : "Show activity panel"}
                className="hidden xl:inline-flex h-7 items-center gap-1.5 rounded-md border border-slate-200 bg-white hover:bg-slate-50 px-2.5 text-[11.5px] font-medium text-slate-600 transition-colors"
              >
                {activityOpen ? (
                  <PanelRightClose className="w-3.5 h-3.5" />
                ) : (
                  <PanelRightOpen className="w-3.5 h-3.5" />
                )}
                <span>Activity</span>
                {activityEvents.length > 0 && (
                  <span className="font-mono text-[10px] text-slate-500 tabular-nums">
                    {activityEvents.length}
                  </span>
                )}
              </button>
            )}
            <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200 whitespace-nowrap">
              SAP S/4HANA 2025
            </span>
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="md:hidden text-xs font-medium px-2.5 py-1 rounded-md border border-slate-300 text-slate-700"
            >
              Sign out
            </button>
          </div>
        </header>

        {/* Mobile Nav Strip */}
        <div className="md:hidden flex gap-1.5 overflow-x-auto bg-white border-b border-slate-200 px-4 py-2">
          {NAV_ITEMS.map((item) => {
            const active = navView === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setNavView(item.id)}
                className={`whitespace-nowrap px-3 py-1 rounded-md text-xs font-medium ${
                  active ? "bg-brand text-white" : "bg-slate-100 text-slate-700"
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </div>

        <main className="flex-1 w-full max-w-[1520px] mx-auto px-5 lg:px-6 py-5 space-y-4">
          {errorBanner && (
            <div
              role="alert"
              className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-800 flex items-center justify-between gap-2"
            >
              <span className="font-medium">{errorBanner}</span>
              <button
                type="button"
                onClick={() => void loadWorkspaceData()}
                className="px-2.5 py-1 rounded-md bg-white border border-rose-300 font-medium text-rose-700 hover:bg-rose-50 transition-colors"
              >
                Retry
              </button>
            </div>
          )}

          {navView === "workspace" && (
            <div
              className={`grid grid-cols-1 gap-4 items-start ${
                activityOpen ? "xl:grid-cols-[minmax(0,1fr)_296px]" : ""
              }`}
            >
              <div className="min-w-0 space-y-4">
                <SourceEditorPanel
                  presets={presets}
                  selectedPresetId={selectedPresetId}
                  scenarioTitle={scenarioTitle}
                  artifactType={artifactType}
                  abapCode={abapCode}
                  basisLogs={basisLogs}
                  targetPackage={targetPackage}
                  isRunning={isRunning}
                  expanded={editorExpanded}
                  hasResults={Boolean(diff)}
                  onToggleExpanded={() => setEditorExpanded((prev) => !prev)}
                  onSelectPreset={selectPreset}
                  onSelectCustom={() => {
                    setSelectedPresetId("custom");
                    setScenarioTitle("Custom SAP Source Assessment");
                    setArtifactType("hybrid");
                    setEditorExpanded(true);
                  }}
                  onChangeTitle={setScenarioTitle}
                  onChangeArtifactType={setArtifactType}
                  onChangeAbapCode={(next) => {
                    setAbapCode(next);
                    if (selectedPresetId !== "custom") setSelectedPresetId("custom");
                  }}
                  onChangeBasisLogs={(next) => {
                    setBasisLogs(next);
                    if (selectedPresetId !== "custom") setSelectedPresetId("custom");
                  }}
                  onChangeTargetPackage={setTargetPackage}
                  onReset={() => {
                    if (presets[0]) selectPreset(presets[0]);
                  }}
                  onRun={() => void handleRunAssessment()}
                />

                <HitlSafetyGate
                  key={approvalGate?.approval_token ?? "no-gate"}
                  gate={approvalGate}
                  currentUser={currentUser}
                  targetPackage={targetPackage}
                  disabled={isRunning}
                  onDecisionCompleted={handleDecisionCompleted}
                  onOpenLedger={() => setNavView("ledger")}
                  submitDecision={submitTransportDecision}
                />

                {/* Unified Results Panel */}
                <section
                  aria-label="Assessment results"
                  className="rounded-lg border border-slate-200 bg-white overflow-hidden"
                >
                  <div className="px-4 border-b border-slate-200 bg-white flex flex-wrap items-center justify-between gap-2">
                    <div
                      className="flex items-center gap-1 -mb-px"
                      role="tablist"
                      aria-label="Result views"
                    >
                      <button
                        type="button"
                        role="tab"
                        aria-selected={workspaceTab === "diff"}
                        onClick={() => setWorkspaceTab("diff")}
                        className={`px-3 py-2.5 text-xs font-medium border-b-2 transition-colors ${
                          workspaceTab === "diff"
                            ? "border-brand text-brand"
                            : "border-transparent text-slate-500 hover:text-slate-800"
                        }`}
                      >
                        Code Comparison
                        {diff && (
                          <span className="ml-1.5 font-mono text-[10.5px] text-slate-400 tabular-nums">
                            {diff.findings.length}
                          </span>
                        )}
                      </button>
                      <button
                        type="button"
                        role="tab"
                        aria-selected={workspaceTab === "risk"}
                        onClick={() => setWorkspaceTab("risk")}
                        className={`px-3 py-2.5 text-xs font-medium border-b-2 transition-colors ${
                          workspaceTab === "risk"
                            ? "border-brand text-brand"
                            : "border-transparent text-slate-500 hover:text-slate-800"
                        }`}
                      >
                        Risk &amp; Effort
                      </button>
                      <button
                        type="button"
                        role="tab"
                        aria-selected={workspaceTab === "basis"}
                        onClick={() => setWorkspaceTab("basis")}
                        className={`px-3 py-2.5 text-xs font-medium border-b-2 transition-colors ${
                          workspaceTab === "basis"
                            ? "border-brand text-brand"
                            : "border-transparent text-slate-500 hover:text-slate-800"
                        }`}
                      >
                        Incident Diagnostics
                        {hasIncident && (
                          <span
                            aria-label="Incident detected"
                            className="ml-1.5 inline-block w-1.5 h-1.5 rounded-full bg-rose-500 align-middle"
                          />
                        )}
                      </button>
                    </div>

                    {diff && (
                      <div className="flex flex-wrap items-center gap-2.5 py-1.5 text-[11px] font-mono tabular-nums text-slate-600">
                        <span>
                          Score <strong className="text-slate-900">{diff.clean_core_before}</strong>
                          {" → "}
                          <strong className="text-emerald-700">{diff.clean_core_after}</strong>
                          <span className="text-slate-400"> (Level {diff.clean_core_level_after})</span>
                        </span>
                        {mlPrediction && (
                          <>
                            <span className="text-slate-300">·</span>
                            <span>
                              <strong className="text-slate-900">{mlPrediction.risk_tier}</strong>
                              {" · "}
                              {mlPrediction.estimated_hours_saved}h saved
                            </span>
                          </>
                        )}
                        {stagedStatus === "STAGED" && (
                          <span className="px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold text-[10px]">
                            STAGED
                          </span>
                        )}
                      </div>
                    )}
                  </div>

                  <div
                    className={`transition-opacity duration-150 ${
                      isRunning && diff ? "opacity-60" : "opacity-100"
                    }`}
                  >
                    {workspaceTab === "diff" && <DiffViewer diff={diff} />}
                    {workspaceTab === "risk" && (
                      <div className="p-4 bg-slate-50/40">
                        <MlAttributionPanel mlPrediction={mlPrediction} />
                      </div>
                    )}
                    {workspaceTab === "basis" && (
                      <div className="p-4 bg-slate-50/40">
                        <BasisTriagePanel
                          triage={diff?.basis_triage}
                          hasBasisLogs={Boolean(basisLogs.trim())}
                        />
                      </div>
                    )}
                  </div>
                </section>
              </div>

              {activityOpen && (
                <div className="xl:sticky xl:top-[76px]">
                  <McpTracePanel events={activityEvents} isRunning={isRunning} />
                </div>
              )}
            </div>
          )}

          {navView === "incidents" && (
            <div className="space-y-4">
              {!hasIncident && (
                <div className="rounded-lg border border-slate-200 bg-white px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
                  <div className="text-xs text-slate-600">
                    Load the sample production incident (ST22 memory dump, SM21 rollback, and lock overflow) to inspect diagnostics.
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      const p = presets.find((x) => x.id === "basis_crash_cascade");
                      if (p) {
                        selectPreset(p);
                        setNavView("workspace");
                      }
                    }}
                    className="h-8 rounded-md bg-brand hover:bg-brand-hover text-white text-xs font-medium px-3.5 transition-colors shrink-0"
                  >
                    Open Crash Cascade Sample
                  </button>
                </div>
              )}
              {hasIncident ? (
                <BasisTriagePanel
                  triage={diff?.basis_triage}
                  hasBasisLogs={Boolean(basisLogs.trim())}
                />
              ) : (
                <div className="rounded-lg border border-slate-200 bg-white">
                  <BasisTriagePanel
                    triage={diff?.basis_triage}
                    hasBasisLogs={Boolean(basisLogs.trim())}
                  />
                </div>
              )}
            </div>
          )}

          {navView === "risk" &&
            (mlPrediction ? (
              <MlAttributionPanel mlPrediction={mlPrediction} />
            ) : (
              <div className="rounded-lg border border-slate-200 bg-white">
                <MlAttributionPanel mlPrediction={mlPrediction} />
              </div>
            ))}

          {navView === "ledger" && (
            <AuditLedgerTable
              entries={ledger}
              verification={verification}
              onVerify={() => void handleVerifyChain()}
              verifyState={verifyState}
              verifyError={verifyError}
            />
          )}

          {navView === "guidance" && <GuidanceLibraryPanel docs={guidanceDocs} />}
        </main>
      </div>
    </div>
  );
}
