import { type LucideIcon } from "lucide-react";
import clsx from "clsx";

interface StatWidgetProps {
  label: string;
  value: string;
  hint?: string;
  icon: LucideIcon;
  tone?: "brand" | "critical" | "high" | "low" | "neutral";
}

const toneStyles: Record<NonNullable<StatWidgetProps["tone"]>, string> = {
  brand: "text-brand-indigo bg-brand-indigo/10 border-brand-indigo/30",
  critical: "text-risk-critical bg-risk-critical/10 border-risk-critical/30",
  high: "text-risk-high bg-risk-high/10 border-risk-high/30",
  low: "text-risk-low bg-risk-low/10 border-risk-low/30",
  neutral: "text-slate-300 bg-white/5 border-white/10",
};

export function StatWidget({ label, value, hint, icon: Icon, tone = "neutral" }: StatWidgetProps) {
  return (
    <div className="card card-hover p-5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</p>
          <p className="mt-2 text-3xl font-bold text-white">{value}</p>
          {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
        </div>
        <div className={clsx("rounded-xl border p-2.5", toneStyles[tone])}>
          <Icon size={20} strokeWidth={2} />
        </div>
      </div>
    </div>
  );
}
