import clsx from "clsx";
import { CheckCircle2, Clock, Loader2, XCircle } from "lucide-react";
import type { AnalysisSummary, AnalysisStatus } from "../types/api";
import { formatDateTime, formatScore, riskScoreTone } from "../lib/format";

interface AnalysisHistoryProps {
  analyses: AnalysisSummary[];
  selectedId: string | null;
  onSelect: (analysisId: string) => void;
  loading?: boolean;
}

const statusMeta: Record<AnalysisStatus, { icon: typeof CheckCircle2; className: string; label: string }> = {
  completed: { icon: CheckCircle2, className: "text-risk-low", label: "Completed" },
  running: { icon: Loader2, className: "text-brand-indigo animate-spin", label: "Running" },
  pending: { icon: Clock, className: "text-slate-400", label: "Pending" },
  failed: { icon: XCircle, className: "text-risk-critical", label: "Failed" },
};

export function AnalysisHistory({ analyses, selectedId, onSelect, loading }: AnalysisHistoryProps) {
  return (
    <div className="card flex h-full flex-col p-5">
      <h2 className="text-base font-semibold text-white">Analysis history</h2>
      <p className="mt-0.5 text-sm text-slate-400">Every review the board has run for this project.</p>

      <div className="mt-4 -mx-1 flex-1 space-y-2 overflow-y-auto px-1 scrollbar-thin">
        {loading && <p className="px-2 py-6 text-center text-sm text-slate-500">Loading…</p>}

        {!loading && analyses.length === 0 && (
          <p className="px-2 py-6 text-center text-sm text-slate-500">
            No analyses yet — upload a specification to get the board's first verdict.
          </p>
        )}

        {analyses.map((analysis) => {
          const meta = statusMeta[analysis.status];
          const Icon = meta.icon;
          const tone = analysis.overall_risk_score !== null ? riskScoreTone(analysis.overall_risk_score) : null;
          const active = analysis.id === selectedId;

          return (
            <button
              key={analysis.id}
              onClick={() => onSelect(analysis.id)}
              className={clsx(
                "w-full rounded-xl border px-3.5 py-3 text-left transition-colors",
                active
                  ? "border-brand-indigo/50 bg-brand-indigo/10"
                  : "border-canvas-border bg-canvas-raised/40 hover:border-brand-indigo/30",
              )}
            >
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-1.5 text-xs font-medium text-slate-400">
                  <Icon size={13} className={meta.className} />
                  {meta.label}
                </span>
                <span className="text-xs text-slate-500">{formatDateTime(analysis.created_at)}</span>
              </div>
              <div className="mt-2 flex items-baseline gap-2">
                <span className={clsx("text-lg font-bold", tone?.text ?? "text-slate-500")}>
                  {formatScore(analysis.overall_risk_score)}
                </span>
                <span className="text-xs text-slate-500">risk score · {tone?.label ?? "pending"}</span>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
