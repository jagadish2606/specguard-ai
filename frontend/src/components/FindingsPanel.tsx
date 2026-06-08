import { useMemo, useState } from "react";
import clsx from "clsx";
import { AlertTriangle, FileWarning, Network, ScrollText, ShieldAlert } from "lucide-react";
import type { Analysis, ReasoningBlock } from "../types/api";
import { ReasoningCard } from "./ReasoningCard";

interface FindingsPanelProps {
  analysis: Analysis;
}

type TabKey = "summary" | "requirements" | "security" | "scalability" | "report";

const TABS: { key: TabKey; label: string; icon: typeof ScrollText }[] = [
  { key: "summary", label: "Executive summary", icon: ScrollText },
  { key: "requirements", label: "Contradictions & gaps", icon: FileWarning },
  { key: "security", label: "Security findings", icon: ShieldAlert },
  { key: "scalability", label: "Scalability findings", icon: Network },
  { key: "report", label: "Full reasoning report", icon: AlertTriangle },
];

export function FindingsPanel({ analysis }: FindingsPanelProps) {
  const [tab, setTab] = useState<TabKey>("summary");

  const requirementGroups = useMemo(() => {
    const out = analysis.requirement_agent_output;
    if (!out) return [];
    return [
      { title: "Contradictions", blocks: out.contradictions, severity: "high" as const },
      { title: "Missing requirements", blocks: out.missing_requirements, severity: "medium" as const },
      { title: "Ambiguities", blocks: out.ambiguities, severity: "low" as const },
    ].filter((g) => g.blocks.length > 0);
  }, [analysis.requirement_agent_output]);

  const securityGroups = useMemo(() => {
    const out = analysis.security_agent_output;
    if (!out) return [];
    return [
      { title: "Critical security risks", blocks: out.critical_security_risks, severity: "critical" as const },
      { title: "High security risks", blocks: out.high_risks, severity: "high" as const },
    ].filter((g) => g.blocks.length > 0);
  }, [analysis.security_agent_output]);

  const scalabilityGroups = useMemo(() => {
    const out = analysis.scalability_agent_output;
    if (!out) return [];
    return [
      { title: "Availability risks", blocks: out.availability_risks, severity: "critical" as const },
      { title: "Scalability risks", blocks: out.scalability_risks, severity: "high" as const },
    ].filter((g) => g.blocks.length > 0);
  }, [analysis.scalability_agent_output]);

  return (
    <div className="card flex flex-col">
      <div className="flex flex-wrap gap-1 border-b border-canvas-border p-2">
        {TABS.map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={clsx(
              "flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors",
              tab === key ? "bg-brand-gradient text-white shadow-md shadow-brand-indigo/30" : "text-slate-400 hover:bg-white/5 hover:text-slate-200",
            )}
          >
            <Icon size={15} />
            {label}
          </button>
        ))}
      </div>

      <div className="space-y-5 p-5">
        {tab === "summary" && <SummaryTab analysis={analysis} />}

        {tab === "requirements" && (
          <GroupedBlocks
            groups={requirementGroups}
            sourceAgent="requirement_agent"
            empty="The Requirement Agent did not surface contradictions, gaps, or ambiguities."
          />
        )}

        {tab === "security" && (
          <GroupedBlocks
            groups={securityGroups}
            sourceAgent="security_agent"
            empty="The Security Agent did not surface critical or high-severity risks."
            extraRecommendations={analysis.security_agent_output?.recommendations}
          />
        )}

        {tab === "scalability" && (
          <GroupedBlocks
            groups={scalabilityGroups}
            sourceAgent="scalability_agent"
            empty="The Scalability Agent did not surface scalability or availability risks."
            extraRecommendations={analysis.scalability_agent_output?.recommendations}
          />
        )}

        {tab === "report" && <FullReportTab analysis={analysis} />}
      </div>
    </div>
  );
}

function SummaryTab({ analysis }: { analysis: Analysis }) {
  const judge = analysis.judge_agent_output;
  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-brand-indigo/20 bg-brand-gradient-soft p-5">
        <p className="text-xs font-semibold uppercase tracking-wider text-brand-indigo">Judge Agent verdict</p>
        <p className="mt-2 text-sm leading-relaxed text-slate-200">
          {judge?.summary ?? analysis.executive_summary ?? "The board has not produced a verdict for this analysis yet."}
        </p>
      </div>

      {judge && (judge.critical_findings.length > 0 || judge.high_findings.length > 0) && (
        <div className="space-y-3">
          <p className="text-sm font-semibold text-slate-200">Top findings the board flagged for immediate attention</p>
          {judge.critical_findings.map((block, idx) => (
            <ReasoningCard key={`c-${idx}`} block={block} severity="critical" sourceAgent="judge_agent" defaultOpen={idx === 0} />
          ))}
          {judge.high_findings.map((block, idx) => (
            <ReasoningCard key={`h-${idx}`} block={block} severity="high" sourceAgent="judge_agent" />
          ))}
        </div>
      )}
    </div>
  );
}

function FullReportTab({ analysis }: { analysis: Analysis }) {
  const sections: { title: string; blocks: ReasoningBlock[]; severity: "critical" | "high" | "medium" | "low"; agent: string }[] = [];

  if (analysis.requirement_agent_output) {
    const r = analysis.requirement_agent_output;
    sections.push({ title: "Contradictions", blocks: r.contradictions, severity: "high", agent: "requirement_agent" });
    sections.push({ title: "Missing requirements", blocks: r.missing_requirements, severity: "medium", agent: "requirement_agent" });
    sections.push({ title: "Ambiguities", blocks: r.ambiguities, severity: "low", agent: "requirement_agent" });
  }
  if (analysis.security_agent_output) {
    const s = analysis.security_agent_output;
    sections.push({ title: "Critical security risks", blocks: s.critical_security_risks, severity: "critical", agent: "security_agent" });
    sections.push({ title: "High security risks", blocks: s.high_risks, severity: "high", agent: "security_agent" });
  }
  if (analysis.scalability_agent_output) {
    const s = analysis.scalability_agent_output;
    sections.push({ title: "Availability risks", blocks: s.availability_risks, severity: "critical", agent: "scalability_agent" });
    sections.push({ title: "Scalability risks", blocks: s.scalability_risks, severity: "high", agent: "scalability_agent" });
  }

  const populated = sections.filter((s) => s.blocks.length > 0);

  if (populated.length === 0) {
    return <p className="text-sm text-slate-500">No detailed findings are available for this analysis yet.</p>;
  }

  return (
    <div className="space-y-6">
      <p className="text-sm text-slate-400">
        Every reasoning unit produced by the board, end to end — each one traces a finding through its evidence,
        reasoning, impact, and recommendation, exactly as the agents derived it.
      </p>
      {populated.map((section) => (
        <div key={section.title} className="space-y-2.5">
          <p className="text-sm font-semibold text-slate-200">{section.title}</p>
          {section.blocks.map((block, idx) => (
            <ReasoningCard key={`${section.title}-${idx}`} block={block} severity={section.severity} sourceAgent={section.agent} />
          ))}
        </div>
      ))}
    </div>
  );
}

function GroupedBlocks({
  groups,
  sourceAgent,
  empty,
  extraRecommendations,
}: {
  groups: { title: string; blocks: ReasoningBlock[]; severity: "critical" | "high" | "medium" | "low" }[];
  sourceAgent: string;
  empty: string;
  extraRecommendations?: string[];
}) {
  if (groups.length === 0 && (!extraRecommendations || extraRecommendations.length === 0)) {
    return <p className="text-sm text-slate-500">{empty}</p>;
  }

  return (
    <div className="space-y-6">
      {groups.map((group) => (
        <div key={group.title} className="space-y-2.5">
          <p className="text-sm font-semibold text-slate-200">
            {group.title} <span className="text-slate-500">({group.blocks.length})</span>
          </p>
          {group.blocks.map((block, idx) => (
            <ReasoningCard key={`${group.title}-${idx}`} block={block} severity={group.severity} sourceAgent={sourceAgent} />
          ))}
        </div>
      ))}

      {extraRecommendations && extraRecommendations.length > 0 && (
        <div className="rounded-xl border border-canvas-border bg-canvas-raised/40 p-4">
          <p className="text-sm font-semibold text-slate-200">Board-level recommendations</p>
          <ul className="mt-2 space-y-1.5">
            {extraRecommendations.map((rec, idx) => (
              <li key={idx} className="flex gap-2 text-sm text-slate-400">
                <span className="text-brand-indigo">→</span>
                {rec}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
