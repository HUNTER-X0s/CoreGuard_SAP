import {
  ApprovalGatePayload,
  ArtifactType,
  AuthResponse,
  AuthenticatedUser,
  DiffPayload,
  GuidanceDoc,
  HealthStatus,
  LedgerEntry,
  LedgerVerificationResult,
  MLPredictionResult,
  PresetScenario,
  TransportStageResponse,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8002";
const SESSION_KEY = "coreguard_session_token";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(SESSION_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(SESSION_KEY, token);
  } else {
    window.localStorage.removeItem(SESSION_KEY);
  }
}

function authHeaders(extra?: Record<string, string>): Record<string, string> {
  const token = getStoredToken();
  return {
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(extra ?? {}),
  };
}

export class UnauthorizedError extends Error {
  constructor(message = "Session expired. Please sign in again.") {
    super(message);
    this.name = "UnauthorizedError";
  }
}

async function getJson<T>(path: string, requireAuth = true): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    cache: "no-store",
    headers: requireAuth ? authHeaders() : undefined,
  });
  if (res.status === 401 && requireAuth) {
    throw new UnauthorizedError();
  }
  if (!res.ok) {
    throw new Error(`Request failed (${res.status})`);
  }
  return (await res.json()) as T;
}

export function fetchHealth(): Promise<HealthStatus> {
  return getJson<HealthStatus>("/api/v1/health", false);
}

export async function loginWithPassword(email: string, password: string): Promise<AuthResponse> {
  const res = await fetch(`${API_BASE}/api/v1/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  const body = await res.json();
  if (!res.ok) {
    throw new Error(typeof body?.detail === "string" ? body.detail : "Invalid credentials.");
  }
  setStoredToken(body.access_token);
  return body as AuthResponse;
}

export async function registerReviewer(params: {
  email: string;
  full_name: string;
  password: string;
  department: string;
}): Promise<AuthResponse> {
  const res = await fetch(`${API_BASE}/api/v1/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  const body = await res.json();
  if (!res.ok) {
    throw new Error(typeof body?.detail === "string" ? body.detail : "Could not create account.");
  }
  setStoredToken(body.access_token);
  return body as AuthResponse;
}

export function fetchCurrentUser(): Promise<AuthenticatedUser> {
  return getJson<AuthenticatedUser>("/api/v1/auth/me", true);
}

export async function logoutSession(): Promise<void> {
  try {
    await fetch(`${API_BASE}/api/v1/auth/logout`, {
      method: "POST",
      headers: authHeaders(),
    });
  } catch {
    // ignore network error on logout
  } finally {
    setStoredToken(null);
  }
}

export function fetchPresets(): Promise<PresetScenario[]> {
  return getJson<PresetScenario[]>("/api/v1/presets", true);
}

export function fetchGuidance(): Promise<GuidanceDoc[]> {
  return getJson<GuidanceDoc[]>("/api/v1/guidance", true);
}

export function fetchLedger(): Promise<LedgerEntry[]> {
  return getJson<LedgerEntry[]>("/api/v1/ledger?limit=50", true);
}

export function verifyLedgerChain(): Promise<LedgerVerificationResult> {
  return getJson<LedgerVerificationResult>("/api/v1/ledger/verify", true);
}

export async function submitTransportDecision(params: {
  approval_token: string;
  approved_by: string;
  target_package: string;
  human_approved: boolean;
  decision: "APPROVE" | "REJECT";
  notes: string;
}): Promise<TransportStageResponse> {
  const res = await fetch(`${API_BASE}/api/v1/transports/approve`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(params),
  });
  if (res.status === 401) {
    throw new UnauthorizedError();
  }
  const body = await res.json();
  if (!res.ok) {
    const detail = body?.detail;
    if (detail && typeof detail === "object") {
      return detail as TransportStageResponse;
    }
    throw new Error(typeof detail === "string" ? detail : `Approval request failed (${res.status})`);
  }
  return body as TransportStageResponse;
}

export interface StreamCallbacks {
  onThought: (data: { run_id: string; step: number; title: string; detail: string; timestamp: string }) => void;
  onDiscovery: (data: { run_id: string; latency_ms: number; tools: Array<{ name: string }>; timestamp: string }) => void;
  onToolCall: (data: { run_id: string; tool: string; arguments: Record<string, unknown>; timestamp: string }) => void;
  onObservation: (data: { run_id: string; tool: string; latency_ms: number; summary: string; timestamp: string }) => void;
  onRiskPrediction: (data: { run_id: string; latency_ms: number; payload: MLPredictionResult; timestamp: string }) => void;
  onDiffReady: (data: DiffPayload) => void;
  onAwaitingApproval: (data: ApprovalGatePayload) => void;
  onCompleted: (data: Record<string, unknown>) => void;
  onError: (message: string) => void;
}

export async function streamAnalysis(
  payload: {
    scenario_id: string;
    scenario_title: string;
    artifact_type: ArtifactType;
    abap_code: string;
    basis_logs: string;
    target_package: string;
  },
  callbacks: StreamCallbacks,
  signal?: AbortSignal
): Promise<void> {
  const res = await fetch(`${API_BASE}/api/v1/analyze/stream`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
    signal,
  });

  if (res.status === 401) {
    throw new UnauthorizedError();
  }

  if (!res.ok || !res.body) {
    let errText = `Assessment error (${res.status})`;
    try {
      const json = await res.json();
      if (json?.detail) errText = String(json.detail);
    } catch {
      // ignore parse fallback
    }
    callbacks.onError(errText);
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() ?? "";

    for (const chunk of chunks) {
      if (!chunk.trim()) continue;
      let eventType = "message";
      const dataLines: string[] = [];
      for (const line of chunk.split("\n")) {
        if (line.startsWith("event:")) {
          eventType = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice(5).trim());
        }
      }
      if (!dataLines.length) continue;
      const rawData = dataLines.join("\n");
      let parsed: Record<string, unknown>;
      try {
        parsed = JSON.parse(rawData) as Record<string, unknown>;
      } catch {
        continue;
      }

      switch (eventType) {
        case "thought":
          callbacks.onThought(parsed as never);
          break;
        case "mcp_discovery":
          callbacks.onDiscovery(parsed as never);
          break;
        case "tool_call":
          callbacks.onToolCall(parsed as never);
          break;
        case "observation":
          callbacks.onObservation(parsed as never);
          break;
        case "ml_prediction":
          callbacks.onRiskPrediction(parsed as never);
          break;
        case "diff_ready":
          callbacks.onDiffReady(parsed as unknown as DiffPayload);
          break;
        case "awaiting_approval":
          callbacks.onAwaitingApproval(parsed as unknown as ApprovalGatePayload);
          break;
        case "completed":
          callbacks.onCompleted(parsed);
          break;
        case "error":
          callbacks.onError(String(parsed.message ?? "Assessment halted."));
          break;
      }
    }
  }
}
