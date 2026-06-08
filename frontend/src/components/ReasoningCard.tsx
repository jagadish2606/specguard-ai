import { useState } from "react";
import { ChevronDown, FileSearch, Lightbulb, ShieldAlert, Sparkles } from "lucide-react";
import clsx from "clsx";
import type { FindingSeverity, ReasoningBlock } from "../types/api";
import { severityStyles } from "../lib/format";

interface ReasoningCardProps {
  block: ReasoningBlock;
  severity?: FindingSeverity;
  sourceAgent?: string;
  defaultOpen?: boolean;
}

const ROWS: { key: keyof ReasoningBlock; label: string; icon: typeof FileSearch }[] = [
  { key: "evidence", label: "Evidence", icon: FileSearch },
  { key: "reasoning", label: "Reasoning", icon: Lightbulb },
  { key: "impact", label: "Impact", icon: ShieldAlert },
  { key: "recommendation", label: "Recommendation", icon: Sparkles },
];

export function ReasoningCard({ block, severity, sourceAgent, defaultOpen = false }: ReasoningCardProps) {
  const [open, setOpen] = useState(defaultOpen);
  const sev = severity ? severityStyles[severity] : null;

  return (
    <div className="card overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-start justify-between gap-4 px-5 py-4 text-left transition-colors hover:bg-white/[0.02]"
      >
        <div className="flex items-start gap-3">
          {sev && <span className={clsx("mt-1.5 h-2 w-2 shrink-0 rounded-full", sev.dot)} />}
          <div>
            <p className="font-semibold text-slate-100">{block.finding}</p>
            <div className="mt-1.5 flex flex-wrap items-center gap-2">
              {sev && <span className={clsx("pill", sev.pill)}>{sev.label}</span>}
              {sourceAgent && (
                <span className="pill border-white/10 bg-white/5 text-slate-400">{sourceAgent.replace(/_/g, " ")}</span>
              )}
              <span className="text-xs text-slate-500">Confidence {Math.round(block.confidence * 100)}%</span>
            </div>
          </div>
        </div>
        <ChevronDown size={18} className={clsx("mt-1 shrink-0 text-slate-500 transition-transform", open && "rotate-180")} />
      </button>

      {open && (
        <div className="space-y-3 border-t border-canvas-border px-5 py-4">
          {ROWS.map(({ key, label, icon: Icon }) => (
            <div key={key} className="flex gap-3">
              <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-canvas-border bg-canvas-raised text-brand-indigo">
                <Icon size={14} />
              </div>
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{label}</p>
                <p className="mt-0.5 text-sm leading-relaxed text-slate-300">{block[key] as string}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
