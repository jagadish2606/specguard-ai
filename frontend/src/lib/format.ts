import type { FindingSeverity } from "../types/api";

export const severityStyles: Record<FindingSeverity, { dot: string; pill: string; label: string }> = {
  critical: { dot: "bg-risk-critical", pill: "border-risk-critical/40 bg-risk-critical/10 text-risk-critical", label: "Critical" },
  high: { dot: "bg-risk-high", pill: "border-risk-high/40 bg-risk-high/10 text-risk-high", label: "High" },
  medium: { dot: "bg-risk-medium", pill: "border-risk-medium/40 bg-risk-medium/10 text-risk-medium", label: "Medium" },
  low: { dot: "bg-risk-low", pill: "border-risk-low/40 bg-risk-low/10 text-risk-low", label: "Low" },
  info: { dot: "bg-risk-info", pill: "border-risk-info/40 bg-risk-info/10 text-risk-info", label: "Info" },
};

export function riskScoreTone(score: number): { text: string; ring: string; label: string } {
  if (score >= 70) return { text: "text-risk-critical", ring: "stroke-risk-critical", label: "Severe" };
  if (score >= 40) return { text: "text-risk-high", ring: "stroke-risk-high", label: "Elevated" };
  if (score >= 15) return { text: "text-risk-medium", ring: "stroke-risk-medium", label: "Moderate" };
  return { text: "text-risk-low", ring: "stroke-risk-low", label: "Low" };
}

export function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return `${Math.round(value * 100)}%`;
}

export function formatScore(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return value.toFixed(0);
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function titleCase(value: string): string {
  return value
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}
