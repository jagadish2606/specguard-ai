import { riskScoreTone } from "../lib/format";

interface RiskScoreGaugeProps {
  score: number | null;
  confidence: number | null;
}

const RADIUS = 54;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

export function RiskScoreGauge({ score, confidence }: RiskScoreGaugeProps) {
  const safeScore = score ?? 0;
  const tone = riskScoreTone(safeScore);
  const offset = CIRCUMFERENCE - (safeScore / 100) * CIRCUMFERENCE;

  return (
    <div className="card p-6">
      <p className="text-xs font-medium uppercase tracking-wider text-slate-400">Overall Risk Score</p>
      <div className="mt-4 flex items-center gap-6">
        <div className="relative h-32 w-32 shrink-0">
          <svg viewBox="0 0 120 120" className="h-32 w-32 -rotate-90">
            <circle cx="60" cy="60" r={RADIUS} fill="none" stroke="currentColor" strokeWidth="10" className="text-canvas-border" />
            {score !== null && (
              <circle
                cx="60"
                cy="60"
                r={RADIUS}
                fill="none"
                strokeWidth="10"
                strokeLinecap="round"
                className={tone.ring}
                style={{
                  stroke: "currentColor",
                  strokeDasharray: CIRCUMFERENCE,
                  strokeDashoffset: offset,
                  transition: "stroke-dashoffset 0.6s ease",
                }}
              />
            )}
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className={`text-3xl font-extrabold ${tone.text}`}>{score !== null ? Math.round(score) : "—"}</span>
            <span className="text-[11px] text-slate-500">/ 100</span>
          </div>
        </div>
        <div className="space-y-2">
          <span className={`pill ${score !== null ? `border-current/30 ${tone.text} bg-current/10` : "border-white/10 text-slate-400"}`}>
            {score !== null ? tone.label : "Awaiting analysis"}
          </span>
          <p className="text-sm text-slate-400">
            Board confidence:{" "}
            <span className="font-semibold text-slate-200">
              {confidence !== null && confidence !== undefined ? `${Math.round(confidence * 100)}%` : "—"}
            </span>
          </p>
          <p className="max-w-xs text-xs leading-relaxed text-slate-500">
            Aggregated by the Judge Agent from Requirement, Security, and Scalability findings — 0 means the
            spec is ready to build from, 100 means it should not move into development yet.
          </p>
        </div>
      </div>
    </div>
  );
}
