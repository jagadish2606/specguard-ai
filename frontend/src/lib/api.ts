import axios from "axios";
import type {
  Analysis,
  AnalysisSummary,
  Document,
  HealthStatus,
  Project,
} from "../types/api";

// In dev, Vite proxies /api -> http://localhost:8000 (see vite.config.ts).
// In production, set VITE_API_BASE_URL to the deployed backend's origin.
const baseURL = import.meta.env.VITE_API_BASE_URL || "/api";

export const apiClient = axios.create({ baseURL });

export const api = {
  health: () => apiClient.get<HealthStatus>("/health").then((r) => r.data),

  listProjects: () => apiClient.get<Project[]>("/projects").then((r) => r.data),

  createProject: (payload: { name: string; description?: string }) =>
    apiClient.post<Project>("/projects", payload).then((r) => r.data),

  uploadDocument: (projectId: string, file: File, onProgress?: (pct: number) => void) => {
    const form = new FormData();
    form.append("file", file);
    return apiClient
      .post<Document>("/upload-document", form, {
        params: { project_id: projectId },
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (onProgress && evt.total) onProgress(Math.round((evt.loaded / evt.total) * 100));
        },
      })
      .then((r) => r.data);
  },

  runAnalysis: (documentId: string) =>
    apiClient.post<Analysis>("/analyze", { document_id: documentId }).then((r) => r.data),

  getAnalysis: (analysisId: string) =>
    apiClient.get<Analysis>(`/analysis/${analysisId}`).then((r) => r.data),

  listAnalyses: (projectId?: string) =>
    apiClient
      .get<AnalysisSummary[]>("/analyses", { params: projectId ? { project_id: projectId } : {} })
      .then((r) => r.data),
};
