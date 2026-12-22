"use client";

import { useState } from "react";
import { ArrowRight, CheckCircle2, Eye, EyeOff, Lock, Shield } from "lucide-react";
import { loginWithPassword, registerReviewer } from "@/lib/api";
import { AuthResponse } from "@/lib/types";

interface LoginScreenProps {
  onAuthenticated: (auth: AuthResponse) => void;
}

export function LoginScreen({ onAuthenticated }: LoginScreenProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [fullName, setFullName] = useState("");
  const [department, setDepartment] = useState("S/4HANA Transformation");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const auth =
        mode === "login"
          ? await loginWithPassword(email, password)
          : await registerReviewer({
              email,
              full_name: fullName,
              password,
              department,
            });
      onAuthenticated(auth);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-[#f7f8fa]">
      {/* Left Warm Cream Brand Panel */}
      <div className="lg:col-span-5 bg-[#f6f1e8] login-grid border-b lg:border-b-0 lg:border-r border-[#e4dace] text-[#2b241d] p-8 lg:p-14 flex flex-col justify-between">
        <div className="flex items-center gap-3.5">
          <div className="w-11 h-11 rounded-xl bg-brand flex items-center justify-center shadow-sm shrink-0">
            <Shield className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="text-2xl font-bold tracking-tight text-[#231d17] leading-tight">
              CoreGuard SAP
            </div>
            <div className="text-xs text-[#6f6254]">Clean Core &amp; Change Governance</div>
          </div>
        </div>

        <div className="my-12 space-y-6 max-w-md">
          <div className="inline-flex items-center gap-2 rounded-full bg-white/80 border border-[#dfd4c4] px-3 py-1 text-[11px] font-semibold text-[#4c4237]">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
            <span>S/4HANA 2025 &amp; ABAP Cloud Compliance</span>
          </div>
          <h1 className="text-3xl lg:text-4xl font-bold leading-tight tracking-tight text-[#231d17]">
            Clean Core quality, Basis stability, and release control in one place.
          </h1>
          <p className="text-sm text-[#5c5144] leading-relaxed">
            Review legacy ECC custom code, diagnose ST22 and SM21 production incidents, and approve transport changes with a verified audit trail.
          </p>

          <ul className="space-y-3 pt-2 text-sm text-[#3d352c]">
            <li className="flex items-center gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              <span>Static S/4HANA simplification &amp; ABAP Cloud checks</span>
            </li>
            <li className="flex items-center gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              <span>Short dump, syslog, and enqueue overflow diagnostics</span>
            </li>
            <li className="flex items-center gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              <span>Role-bound transport approvals &amp; integrity ledger</span>
            </li>
          </ul>
        </div>

        <div className="text-xs text-[#736657] flex items-center gap-2">
          <Lock className="w-3.5 h-3.5" />
          <span>Protected Workspace · Session-Verified Sign-Off</span>
        </div>
      </div>

      {/* Right Sign-In Form */}
      <div className="lg:col-span-7 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-7 sm:p-8 space-y-5">
            <div>
              <h2 className="text-xl font-bold text-slate-900">
                {mode === "login" ? "Sign in to CoreGuard SAP" : "Create reviewer account"}
              </h2>
              <p className="text-xs text-slate-500 mt-1">
                {mode === "login"
                  ? "Use your workspace credentials to access assessments and transport approvals."
                  : "Register a reviewer profile to inspect code assessments and approve changes."}
              </p>
            </div>

            {error && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 font-medium">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === "register" && (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Full name
                    </label>
                    <input
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Jordan Patel"
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#0b63ce] focus:outline-none focus:ring-2 focus:ring-blue-500/15"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Department
                    </label>
                    <input
                      type="text"
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#0b63ce] focus:outline-none focus:ring-2 focus:ring-blue-500/15"
                    />
                  </div>
                </>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Work email
                </label>
                <input
                  type="email"
                  required
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@company.com"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#0b63ce] focus:outline-none focus:ring-2 focus:ring-blue-500/15"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Password
                </label>
                <div className="relative">
                  <input
                    type={showPassword ? "text" : "password"}
                    required
                    autoComplete={mode === "login" ? "current-password" : "new-password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter password"
                    className="w-full rounded-lg border border-slate-300 bg-white pl-3 pr-10 py-2 text-sm text-slate-900 focus:border-[#0b63ce] focus:outline-none focus:ring-2 focus:ring-blue-500/15"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 rounded-md text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition"
                  >
                    {showPassword ? (
                      <EyeOff className="w-4 h-4" />
                    ) : (
                      <Eye className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-[#0b63ce] hover:bg-[#0952ab] disabled:opacity-60 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition"
              >
                <span>
                  {submitting
                    ? "Signing in..."
                    : mode === "login"
                      ? "Sign in"
                      : "Create account"}
                </span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </form>

            <div className="pt-2 border-t border-slate-100 text-center text-xs text-slate-500">
              {mode === "login" ? (
                <>
                  Need a reviewer profile?{" "}
                  <button
                    type="button"
                    onClick={() => {
                      setMode("register");
                      setShowPassword(false);
                      setError(null);
                    }}
                    className="text-[#0b63ce] font-semibold hover:underline"
                  >
                    Create account
                  </button>
                </>
              ) : (
                <>
                  Already have an account?{" "}
                  <button
                    type="button"
                    onClick={() => {
                      setMode("login");
                      setShowPassword(false);
                      setError(null);
                    }}
                    className="text-[#0b63ce] font-semibold hover:underline"
                  >
                    Sign in
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
