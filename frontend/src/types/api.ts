// Mirrors backend/app/schemas — kept in sync by hand for this hackathon build.

export type DocumentType = "pdf" | "docx" | "txt";

export type AnalysisStatus = "pending" | "running" | "completed" | "failed";

export type FindingCategory =
  | "contradiction"
  | "missing_requirement"
  | "ambiguity"
  | "security"
  | "scalability"
  | "availability"
  | "implementation_risk";

export type FindingSeverity = "critical" | "high" | "medium" | "low" | "info";

export interface Project {
  id: string;
  name: string;
  description: string | null;
  owner_id: string;
  created_at: string;
  updated_at: string;
}

export interface Document {
  id: string;
  project_id: string;
  filename: string;
  file_type: DocumentType;
  file_size_bytes: number;
  created_at: string;
}

export interface ReasoningBlock {
  finding: string;
  evidence: string;
  reasoning: string;
  impact: string;
  recommendation: string;
  confidence: number;
}

export interface RequirementAgentOutput {
  contradictions: ReasoningBlock[];
  missing_requirements: ReasoningBlock[];
  ambiguities: ReasoningBlock[];
}

export interface SecurityAgentOutput {
  critical_security_risks: ReasoningBlock[];
  high_risks: ReasoningBlock[];
  recommendations: string[];
}

export interface ScalabilityAgentOutput {
  scalability_risks: ReasoningBlock[];
  availability_risks: ReasoningBlock[];
  recommendations: string[];
}

export interface JudgeAgentOutput {
  overall_risk_score: number;
  confidence_score: number;
  critical_findings: ReasoningBlock[];
  high_findings: ReasoningBlock[];
  summary: string;
}

export interface Finding {
  id: string;
  analysis_id: string;
  category: FindingCategory;
  severity: FindingSeverity;
  source_agent: string;
  title: string;
  evidence: string | null;
  reasoning: string | null;
  impact: string | null;
  recommendation: string | null;
  confidence: number;
  created_at: string;
}

export interface AnalysisSummary {
  id: string;
  project_id: string;
  document_id: string;
  status: AnalysisStatus;
  overall_risk_score: number | null;
  confidence_score: number | null;
  created_at: string;
}

export interface Analysis {
  id: string;
  project_id: string;
  document_id: string;
  status: AnalysisStatus;
  overall_risk_score: number | null;
  confidence_score: number | null;
  executive_summary: string | null;
  error_message: string | null;
  requirement_agent_output: RequirementAgentOutput | null;
  security_agent_output: SecurityAgentOutput | null;
  scalability_agent_output: ScalabilityAgentOutput | null;
  judge_agent_output: JudgeAgentOutput | null;
  findings: Finding[];
  created_at: string;
  updated_at: string;
}

export interface HealthStatus {
  status: string;
  app_name: string;
  environment: string;
  azure_openai_configured: boolean;
  foundry_iq_configured: boolean;
}
