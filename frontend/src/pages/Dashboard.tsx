import { useCallback, useEffect, useState } from "react";
import { AlertOctagon, AlertTriangle, Gauge, Lightbulb, ShieldCheck } from "lucide-react";
import { api } from "../lib/api";
import type { Analysis, AnalysisSummary, Project } from "../types/api";
import { formatPercent, formatScore } from "../lib/format";
import { ProjectSwitcher } from "../components/ProjectSwitcher";
import { UploadPanel } from "../components/UploadPanel";
import { AnalysisHistory } from "../components/AnalysisHistory";
import { StatWidget } from "../components/StatWidget";
import { RiskScoreGauge } from "../components/RiskScoreGauge";
import { FindingsPanel } from "../components/FindingsPanel";

export function Dashboard() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState<string | null>(null);

  const [analyses, setAnalyses] = useState<AnalysisSummary[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const [selectedAnalysis, setSelectedAnalysis] = useState<Analysis | null>(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);

  // -- Load projects on mount, default to the most recent one ----------------
  useEffect(() => {
    void (async () => {
      const fetched = await api.listProjects();
      setProjects(fetched);
      if (fetched.length > 0) setProjectId(fetched[0].id);
    })();
  }, []);

  const refreshHistory = useCallback(async (id: string) => {
    setHistoryLoading(true);
    try {
      const fetched = await api.listAnalyses(id);
      setAnalyses(fetched);
      return fetched;
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  // -- Load analysis history whenever the active project changes -------------
  useEffect(() => {
    if (!projectId) {
      setAnalyses([]);
      setSelectedAnalysis(null);
      return;
    }
    void (async () => {
      const fetched = await refreshHistory(projectId);
      if (fetched.length > 0) void loadAnalysis(fetched[0].id);
      else setSelectedAnalysis(null);
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  async function loadAnalysis(analysisId: string) {
    setAnalysisLoading(true);
    try {
      const analysis = await api.getAnalysis(analysisId);
      setSelectedAnalysis(analysis);
    } finally {
      setAnalysisLoading(false);
    }
  }

  async function handleCreateProject(name: string, description: string) {
    const project = await api.createProject({ name, description: description || undefined });
    setProjects((prev) => [project, ...prev]);
    setProjectId(project.id);
  }

  async function handleAnalysisComplete(analysis: Analysis) {
    setSelectedAnalysis(analysis);
    if (projectId) await refreshHistory(projectId);
  }

  const judge = selectedAnalysis?.judge_agent_output ?? null;
  const criticalCount = judge?.critical_findings.length ?? selectedAnalysis?.findings.filter((f) => f.severity === "critical").length ?? 0;
  const highCount = judge?.high_findings.length ?? selectedAnalysis?.findings.filter((f) => f.severity === "high").length ?? 0;
  const recommendationCount =
    (selectedAnalysis?.security_agent_output?.recommendations.length ?? 0) +
    (selectedAnalysis?.scalability_agent_output?.recommendations.length ?? 0);

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-10 border-b border-canvas-border/80 bg-canvas/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-gradient shadow-lg shadow-brand-indigo/30">
              <ShieldCheck size={20} className="text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white">SpecGuard AI</h1>
              <p className="text-xs text-slate-400">An AI Design Review Board that finds expensive software mistakes before development begins.</p>
            </div>
          </div>
          <ProjectSwitcher projects={projects} selectedId={projectId} onSelect={setProjectId} onCreate={handleCreateProject} />
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-6 py-8">
        {/* Top row: upload + history -------------------------------------------------- */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <UploadPanel projectId={projectId} onAnalysisComplete={handleAnalysisComplete} />
          </div>
          <div className="lg:col-span-1">
            <AnalysisHistory analyses={analyses} selectedId={selectedAnalysis?.id ?? null} onSelect={(id) => void loadAnalysis(id)} loading={historyLoading} />
          </div>
        </div>

        {!selectedAnalysis && !analysisLoading && (
          <div className="card flex flex-col items-center gap-3 p-12 text-center">
            <Gauge className="text-slate-600" size={32} />
            <p className="text-sm text-slate-400">
              Upload a specification document above to get the Design Review Board's first risk-scored reasoning report.
            </p>
          </div>
        )}

        {selectedAnalysis && (
          <>
            {/* Widgets row --------------------------------------------------------- */}
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-5">
              <div className="md:col-span-2 xl:col-span-2">
                <RiskScoreGauge score={selectedAnalysis.overall_risk_score} confidence={selectedAnalysis.confidence_score} />
              </div>
              <StatWidget label="Critical issues" value={String(criticalCount)} icon={AlertOctagon} tone="critical" hint="Blocking findings the board flagged" />
              <StatWidget label="High issues" value={String(highCount)} icon={AlertTriangle} tone="high" hint="Serious but non-blocking findings" />
              <StatWidget label="Confidence score" value={formatPercent(selectedAnalysis.confidence_score)} icon={Gauge} tone="brand" hint="Board's confidence in this verdict" />
            </div>

            <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
              <div className="xl:col-span-2">
                <FindingsPanel analysis={selectedAnalysis} />
              </div>
              <div className="space-y-4">
                <StatWidget
                  label="Recommendations"
                  value={String(recommendationCount)}
                  icon={Lightbulb}
                  tone="low"
                  hint="Actionable fixes proposed by Security & Scalability agents"
                />
                <div className="card p-5">
                  <p className="text-xs font-medium uppercase tracking-wider text-slate-400">Risk score</p>
                  <p className="mt-2 text-3xl font-bold text-white">{formatScore(selectedAnalysis.overall_risk_score)}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    Computed by the Judge Agent from the severity, count, and confidence of every specialist finding.
                  </p>
                </div>
                {selectedAnalysis.status === "failed" && selectedAnalysis.error_message && (
                  <div className="card border-risk-critical/30 bg-risk-critical/5 p-5">
                    <p className="text-sm font-semibold text-risk-critical">Analysis failed</p>
                    <p className="mt-1 text-xs text-slate-400">{selectedAnalysis.error_message}</p>
                  </div>
                )}
              </div>
            </div>
          </>
        )}
      </main>

      <footer className="mx-auto max-w-7xl px-6 pb-10 pt-4 text-center text-xs text-slate-600">
        SpecGuard AI · Built for the Microsoft Agents League Hackathon — Reasoning Agents track · Powered by Microsoft Foundry &amp; Foundry IQ
      </footer>
    </div>
  );
}
