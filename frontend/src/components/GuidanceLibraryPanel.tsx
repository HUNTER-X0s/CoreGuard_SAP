"use client";

import { useState } from "react";
import { Search } from "lucide-react";
import { GuidanceDoc } from "@/lib/types";

interface GuidanceLibraryPanelProps {
  docs: GuidanceDoc[];
}

export function GuidanceLibraryPanel({ docs }: GuidanceLibraryPanelProps) {
  const [query, setQuery] = useState("");

  const q = query.trim().toLowerCase();
  const filtered = docs.filter(
    (d) =>
      !q ||
      d.title.toLowerCase().includes(q) ||
      d.sap_note.toLowerCase().includes(q) ||
      d.target_api.toLowerCase().includes(q) ||
      d.category.toLowerCase().includes(q) ||
      d.content.toLowerCase().includes(q)
  );

  return (
    <section className="rounded-lg border border-slate-200 bg-white overflow-hidden">
      <div className="px-5 py-3.5 bg-slate-50/70 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">Simplification &amp; Basis Standards</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Reference documentation applied during code inspections and incident reviews.
          </p>
        </div>
        <div className="relative w-full sm:w-72">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search SAP Note, table, or topic..."
            className="w-full h-8 rounded-md border border-slate-300 bg-white pl-8 pr-3 text-xs text-slate-900 focus:border-brand focus:outline-none focus:ring-2 focus:ring-blue-500/15"
          />
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="p-10 text-center text-xs text-slate-500">
          No reference notes matched &ldquo;{query}&rdquo;.
        </div>
      ) : (
        <div className="divide-y divide-slate-200">
          {filtered.map((doc) => (
            <article
              key={doc.id}
              className="px-5 py-4 hover:bg-slate-50/50 transition-colors space-y-1.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2 min-w-0">
                  <span className="font-mono text-[11px] font-semibold text-brand">
                    Note {doc.sap_note}
                  </span>
                  <h3 className="text-[13px] font-semibold text-slate-900">{doc.title}</h3>
                </div>
                <span className="text-[10.5px] font-medium px-2 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200 shrink-0">
                  {doc.category}
                </span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed max-w-4xl">{doc.content}</p>
              <div className="flex flex-wrap items-center gap-3 pt-1 text-[11px]">
                <span className="font-mono text-slate-700">{doc.target_api}</span>
                <span className="text-slate-300">·</span>
                <span className="text-emerald-700 font-medium">{doc.clean_core_level}</span>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
