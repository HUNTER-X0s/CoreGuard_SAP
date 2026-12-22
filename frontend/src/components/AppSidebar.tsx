"use client";

import {
  BarChart3,
  BookOpen,
  Database,
  LayoutDashboard,
  LogOut,
  PanelLeftClose,
  ServerCrash,
  Shield,
} from "lucide-react";
import { AuthenticatedUser } from "@/lib/types";

export type NavView = "workspace" | "incidents" | "risk" | "ledger" | "guidance";

export const NAV_ITEMS: Array<{ id: NavView; label: string; icon: typeof LayoutDashboard }> = [
  { id: "workspace", label: "Workspace", icon: LayoutDashboard },
  { id: "incidents", label: "System Incidents", icon: ServerCrash },
  { id: "risk", label: "Risk & Effort", icon: BarChart3 },
  { id: "ledger", label: "Transport Ledger", icon: Database },
  { id: "guidance", label: "SAP Guidance", icon: BookOpen },
];

interface AppSidebarProps {
  navView: NavView;
  onSelectView: (view: NavView) => void;
  collapsed: boolean;
  onToggleCollapsed: (next: boolean) => void;
  currentUser: AuthenticatedUser;
  ledgerCount: number;
  onLogout: () => void;
}

export function AppSidebar({
  navView,
  onSelectView,
  collapsed,
  onToggleCollapsed,
  currentUser,
  ledgerCount,
  onLogout,
}: AppSidebarProps) {
  return (
    <aside
      className={`hidden md:flex md:flex-col shrink-0 bg-cream-100 text-[#3d352c] border-r border-cream-300 sticky top-0 h-screen transition-[width] duration-200 ${
        collapsed ? "w-[68px]" : "w-[256px]"
      }`}
    >
      <div
        className={`h-14 border-b border-cream-300 flex items-center shrink-0 ${
          collapsed ? "justify-center px-2" : "justify-between gap-2 px-4"
        }`}
      >
        {collapsed ? (
          <button
            type="button"
            onClick={() => onToggleCollapsed(false)}
            title="Expand CoreGuard SAP sidebar"
            aria-label="Expand sidebar"
            className="w-8 h-8 rounded-lg bg-brand hover:bg-brand-hover flex items-center justify-center transition-colors hover:ring-2 hover:ring-blue-500/25 shrink-0"
          >
            <Shield className="w-4 h-4 text-white" />
          </button>
        ) : (
          <>
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-8 h-8 rounded-lg bg-brand flex items-center justify-center shrink-0">
                <Shield className="w-4 h-4 text-white" />
              </div>
              <div className="min-w-0">
                <div className="text-[16px] font-bold text-[#231d17] tracking-tight truncate leading-tight">
                  CoreGuard SAP
                </div>
                <div className="text-[11px] text-[#6f6254] truncate leading-tight">
                  Clean Core Governance
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={() => onToggleCollapsed(true)}
              title="Collapse sidebar"
              aria-label="Collapse sidebar"
              className="p-1.5 rounded-md text-[#5e5245] hover:text-[#231d17] hover:bg-[#e9e0d2] transition-colors shrink-0"
            >
              <PanelLeftClose className="w-4 h-4" />
            </button>
          </>
        )}
      </div>

      <nav
        aria-label="Primary navigation"
        className={`flex-1 py-3 space-y-0.5 ${collapsed ? "px-2" : "px-2.5"}`}
      >
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = navView === item.id;
          return (
            <button
              key={item.id}
              type="button"
              title={collapsed ? item.label : undefined}
              aria-current={active ? "page" : undefined}
              onClick={() => onSelectView(item.id)}
              className={`w-full flex items-center rounded-md text-[12.5px] font-medium transition-colors ${
                collapsed
                  ? "justify-center px-2 py-2"
                  : "justify-between gap-2.5 px-2.5 py-2"
              } ${
                active
                  ? "bg-brand text-white"
                  : "text-[#4f463c] hover:bg-[#ebe3d5] hover:text-[#231d17]"
              }`}
            >
              <span className="flex items-center gap-2.5 min-w-0">
                <Icon className="w-4 h-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </span>
              {!collapsed && item.id === "ledger" && ledgerCount > 0 && (
                <span
                  className={`text-[10px] font-mono tabular-nums px-1.5 py-0.5 rounded ${
                    active ? "bg-white/20 text-white" : "bg-[#e3d8c7] text-[#4f463c]"
                  }`}
                >
                  {ledgerCount}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      <div
        className={`p-2.5 border-t border-cream-300 space-y-2 shrink-0 ${
          collapsed ? "px-2" : "px-2.5"
        }`}
      >
        <div
          title={collapsed ? `${currentUser.full_name} · ${currentUser.role}` : undefined}
          className={`rounded-md bg-cream-200/80 border border-[#dfd4c4] flex items-center ${
            collapsed ? "justify-center p-1.5" : "gap-2.5 px-2.5 py-2"
          }`}
        >
          <span className="w-7 h-7 rounded-full bg-emerald-600 text-white text-[11px] font-semibold flex items-center justify-center shrink-0">
            {currentUser.initials}
          </span>
          {!collapsed && (
            <div className="min-w-0">
              <div className="text-xs font-medium text-[#231d17] truncate leading-tight">
                {currentUser.full_name}
              </div>
              <div className="text-[10.5px] text-[#6e6152] truncate leading-tight">
                {currentUser.role}
              </div>
            </div>
          )}
        </div>
        <button
          type="button"
          title={collapsed ? "Sign out" : undefined}
          aria-label="Sign out"
          onClick={onLogout}
          className={`w-full inline-flex items-center justify-center gap-1.5 rounded-md border border-cream-400 bg-white/75 hover:bg-[#ebe3d5] text-xs font-medium text-[#4f463c] hover:text-[#231d17] transition-colors ${
            collapsed ? "p-2" : "px-2.5 py-1.5"
          }`}
        >
          <LogOut className="w-3.5 h-3.5 shrink-0" />
          {!collapsed && <span>Sign out</span>}
        </button>
      </div>
    </aside>
  );
}
