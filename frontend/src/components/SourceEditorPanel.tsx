"use client";

import { useState } from "react";
import {
  Activity,
  ChevronDown,
  ChevronUp,
  Code2,
  Columns2,
  FileText,
  Loader2,
  RotateCcw,
} from "lucide-react";
import { ArtifactType, PresetScenario } from "@/lib/types";

type EditorTab = "abap" | "logs" | "split";

interface SourceEditorPanelProps {
  presets: PresetScenario[];
  selectedPresetId: string;
  scenarioTitle: string;
  artifactType: ArtifactType;
  abapCode: string;
  basisLogs: string;
  targetPackage: string;
  isRunning: boolean;
  expanded: boolean;
  hasResults: boolean;
  onToggleExpanded: () => void;
  onSelectPreset: (preset: PresetScenario) => void;
  onSelectCustom: () => void;
  onChangeTitle: (title: string) => void;
  onChangeArtifactType: (type: ArtifactType) => void;
  onChangeAbapCode: (code: string) => void;
  onChangeBasisLogs: (logs: string) => void;
  onChangeTargetPackage: (pkg: string) => void;
  onReset: () => void;
  onRun: () => void;
}

function countLines(text: string): number {
  const trimmed = text.trim();
  return trimmed ? trimmed.split(/\r?\n/).length : 0;
}

function LineNumberedTextarea({
  id,
  value,
  onChange,
  placeholder,
  rows = 12,
}: {
  id: string;
  value: string;
  onChange: (next: string) => void;
  placeholder: string;
  rows?: number;
}) {
  const lines = Math.max(value ? value.split(/\r?\n/).length : 1, rows);

  return (
    <div className="flex min-h-[240px] max-h-[340px] overflow-auto custom-scrollbar bg-white font-mono text-[12px] leading-[1.6]">
      <div
        aria-hidden="true"
        className="w-10 shrink-0 select-none border-r border-slate-100 bg-slate-50/70 py-3 pr-2.5 text-right text-[11px] text-slate-400 tabular-nums"
      >
        {Array.from({ length: lines }, (_, idx) => (
          <div key={idx}>{idx + 1}</div>
        ))}
      </div>
      <textarea
        id={id}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        spellCheck={false}
        wrap="off"
        rows={lines}
        className="flex-1 min-w-0 resize-none border-0 bg-white px-3.5 py-3 text-[12px] leading-[1.6] text-slate-800 placeholder:text-slate-400 whitespace-pre focus:outline-none focus:ring-0 overflow-hidden"
      />
    </div>
  );
}

export function SourceEditorPanel({
  presets,
  selectedPresetId,
  scenarioTitle,
  artifactType,
  abapCode,
  basisLogs,
  targetPackage,
  isRunning,
  expanded,
  hasResults,
  onToggleExpanded,
  onSelectPreset,
  onSelectCustom,
  onChangeTitle,
  onChangeArtifactType,
  onChangeAbapCode,
  onChangeBasisLogs,
  onChangeTargetPackage,
  onReset,
  onRun,
}: SourceEditorPanelProps) {
  const [editorTab, setEditorTab] = useState<EditorTab>("abap");

  const abapLines = countLines(abapCode);
  const logLines = countLines(basisLogs);
  const canRun = !isRunning && Boolean(abapCode.trim() || basisLogs.trim());

  const handlePresetChange = (value: string) => {
    if (value === "custom") {
      onSelectCustom();
      return;
    }
    const found = presets.find((p) => p.id === value);
    if (found) {
      onSelectPreset(found);
      setEditorTab(found.artifact_type === "basis_log" ? "logs" : "abap");
    }
  };

  const activePreset = presets.find((p) => p.id === selectedPresetId);

  return (
    <section
      aria-label="Assessment input"
      className="rounded-lg border border-slate-200 bg-white overflow-hidden"
    >
      {/* Unified Control Bar */}
      <div className="px-4 py-2.5 bg-slate-50/70 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex flex-wrap items-center gap-2 min-w-0 flex-1">
          <div className="flex items-center gap-1.5 min-w-0">
            <label htmlFor="cg-scenario" className="text-[11px] font-medium text-slate-500 whitespace-nowrap">
              Sample
            </label>
            <select
              id="cg-scenario"
              value={selectedPresetId}
              onChange={(e) => handlePresetChange(e.target.value)}
              className="h-8 rounded-md border border-slate-300 bg-white px-2.5 pr-7 text-xs font-medium text-slate-800 max-w-[260px] focus:border-brand focus:outline-none focus:ring-2 focus:ring-blue-500/15"
            >
              {presets.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.badge} — {p.title}
                </option>
              ))}
              <option value="custom">Custom Input</option>
            </select>
          </div>

          <div className="hidden sm:block h-4 w-px bg-slate-200" aria-hidden="true" />

          <div className="flex items-center gap-1.5">
            <label htmlFor="cg-scope" className="text-[11px] font-medium text-slate-500">
              Scope
            </label>
            <select
              id="cg-scope"
              value={artifactType}
              onChange={(e) => onChangeArtifactType(e.target.value as ArtifactType)}
              className="h-8 rounded-md border border-slate-300 bg-white px-2 text-xs text-slate-800 focus:border-brand focus:outline-none focus:ring-2 focus:ring-blue-500/15"
            >
              <option value="abap_sql">ABAP / Open SQL</option>
              <option value="basis_log">Basis Logs</option>
              <option value="hybrid">Code + Logs</option>
            </select>
          </div>

          <div className="flex items-center gap-1.5">
            <label htmlFor="cg-package" className="text-[11px] font-medium text-slate-500 whitespace-nowrap">
              Package
            </label>
            <input
              id="cg-package"
              type="text"
              value={targetPackage}
              onChange={(e) => onChangeTargetPackage(e.target.value)}
              className="h-8 w-36 rounded-md border border-slate-300 bg-white px-2.5 font-mono text-[11.5px] font-medium text-slate-800 focus:border-brand focus:outline-none focus:ring-2 focus:ring-blue-500/15"
            />
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {hasResults && (
            <button
              type="button"
              onClick={onToggleExpanded}
              className="inline-flex h-8 w-[104px] shrink-0 items-center justify-center gap-1 rounded-md border border-slate-200 bg-white hover:bg-slate-50 px-2.5 text-xs font-medium text-slate-600 whitespace-nowrap transition-colors"
            >
              {expanded ? (
                <>
                  <ChevronUp className="w-3.5 h-3.5 shrink-0" />
                  <span>Hide Source</span>
                </>
              ) : (
                <>
                  <ChevronDown className="w-3.5 h-3.5 shrink-0" />
                  <span>Edit Source</span>
                </>
              )}
            </button>
          )}
          <button
            type="button"
            onClick={onReset}
            title="Reset to default sample"
            className="inline-flex h-8 shrink-0 items-center gap-1 rounded-md border border-slate-200 bg-white hover:bg-slate-50 px-2.5 text-xs font-medium text-slate-600 transition-colors"
          >
            <RotateCcw className="w-3.5 h-3.5 shrink-0" />
            <span className="hidden sm:inline">Reset</span>
          </button>
          <button
            type="button"
            disabled={!canRun}
            aria-busy={isRunning}
            onClick={onRun}
            className={`inline-flex h-8 w-[148px] shrink-0 items-center justify-center gap-1.5 rounded-md bg-brand px-3.5 text-xs font-medium text-white whitespace-nowrap transition-colors ${
              isRunning
                ? "opacity-90 cursor-wait"
                : "hover:bg-brand-hover disabled:opacity-50"
            }`}
          >
            {isRunning ? (
              <>
                <Loader2 className="w-3.5 h-3.5 shrink-0 animate-spin" />
                <span>Assessing...</span>
              </>
            ) : (
              <>
                <Activity className="w-3.5 h-3.5 shrink-0" />
                <span>Run Assessment</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Smoothly Collapsible Body */}
      {!expanded && (
        <div className="px-4 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600 bg-white">
          <div className="flex flex-wrap items-center gap-2 min-w-0">
            <span className="font-medium text-slate-900 truncate">{scenarioTitle}</span>
            {activePreset && (
              <span className="text-[11px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200">
                {activePreset.badge}
              </span>
            )}
          </div>
          <div className="flex items-center gap-3 font-mono text-[11px] text-slate-500 tabular-nums shrink-0">
            <span>{abapLines} ABAP {abapLines === 1 ? "line" : "lines"}</span>
            <span className="text-slate-300">·</span>
            <span>{logLines} log {logLines === 1 ? "line" : "lines"}</span>
          </div>
        </div>
      )}

      <div
        className={`grid transition-[grid-template-rows,opacity] duration-200 ease-out ${
          expanded ? "grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0 pointer-events-none"
        }`}
        aria-hidden={!expanded}
      >
        <div className="overflow-hidden">
          {/* Editor Sub-Header: Mode Tabs + Optional Custom Title */}
          <div className="px-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2 bg-white">
            <div className="flex items-center gap-1 -mb-px" role="tablist" aria-label="Source input tabs">
              <button
                type="button"
                role="tab"
                aria-selected={editorTab === "abap"}
                onClick={() => setEditorTab("abap")}
                className={`inline-flex items-center gap-1.5 px-3 py-2 text-xs font-medium border-b-2 transition-colors ${
                  editorTab === "abap"
                    ? "border-brand text-brand"
                    : "border-transparent text-slate-500 hover:text-slate-800"
                }`}
              >
                <Code2 className="w-3.5 h-3.5" />
                <span>ABAP / Open SQL</span>
                <span className="text-[10px] font-mono tabular-nums text-slate-400">
                  {abapLines}
                </span>
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={editorTab === "logs"}
                onClick={() => setEditorTab("logs")}
                className={`inline-flex items-center gap-1.5 px-3 py-2 text-xs font-medium border-b-2 transition-colors ${
                  editorTab === "logs"
                    ? "border-brand text-brand"
                    : "border-transparent text-slate-500 hover:text-slate-800"
                }`}
              >
                <FileText className="w-3.5 h-3.5" />
                <span>Basis Logs</span>
                <span className="text-[10px] font-mono tabular-nums text-slate-400">
                  {logLines}
                </span>
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={editorTab === "split"}
                onClick={() => setEditorTab("split")}
                className={`hidden lg:inline-flex items-center gap-1.5 px-3 py-2 text-xs font-medium border-b-2 transition-colors ${
                  editorTab === "split"
                    ? "border-brand text-brand"
                    : "border-transparent text-slate-500 hover:text-slate-800"
                }`}
              >
                <Columns2 className="w-3.5 h-3.5" />
                <span>Split View</span>
              </button>
            </div>

            {selectedPresetId === "custom" ? (
              <input
                type="text"
                value={scenarioTitle}
                onChange={(e) => onChangeTitle(e.target.value)}
                aria-label="Assessment title"
                placeholder="Assessment title"
                className="my-1.5 h-7 w-64 rounded border border-slate-200 bg-slate-50 px-2 text-xs text-slate-800 focus:bg-white focus:border-brand focus:outline-none"
              />
            ) : (
              <span className="text-[11px] text-slate-500 truncate max-w-[320px] py-2">
                {activePreset?.summary}
              </span>
            )}
          </div>

          {/* Code / Log Editor Surface */}
          {editorTab === "abap" && (
            <LineNumberedTextarea
              id="cg-abap-input"
              value={abapCode}
              onChange={onChangeAbapCode}
              placeholder="Paste legacy ABAP report, class, or Open SQL source..."
            />
          )}

          {editorTab === "logs" && (
            <LineNumberedTextarea
              id="cg-logs-input"
              value={basisLogs}
              onChange={onChangeBasisLogs}
              placeholder="Optional: Paste ST22 short dump, SM21 system log entries, or dev_w0 trace..."
            />
          )}

          {editorTab === "split" && (
            <div className="p-3 bg-slate-50/40 grid grid-cols-1 lg:grid-cols-2 gap-3">
              <div className="min-w-0 rounded-md border border-slate-200 bg-white overflow-hidden">
                <div className="px-3.5 py-1.5 border-b border-slate-100 bg-slate-50/70 text-[10.5px] font-medium uppercase tracking-wide text-slate-500">
                  ABAP / Open SQL Source
                </div>
                <LineNumberedTextarea
                  id="cg-abap-split"
                  value={abapCode}
                  onChange={onChangeAbapCode}
                  placeholder="Paste legacy ABAP or Open SQL source..."
                  rows={10}
                />
              </div>
              <div className="min-w-0 rounded-md border border-slate-200 bg-white overflow-hidden">
                <div className="px-3.5 py-1.5 border-b border-slate-100 bg-slate-50/70 text-[10.5px] font-medium uppercase tracking-wide text-slate-500">
                  Basis System Logs (ST22 / SM21 / dev_w*)
                </div>
                <LineNumberedTextarea
                  id="cg-logs-split"
                  value={basisLogs}
                  onChange={onChangeBasisLogs}
                  placeholder="Optional: Paste ST22 short dump, SM21 system log, or dev_w0 trace..."
                  rows={10}
                />
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
