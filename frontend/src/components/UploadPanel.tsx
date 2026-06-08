import { useRef, useState } from "react";
import { FileText, Loader2, ShieldCheck, UploadCloud } from "lucide-react";
import { api } from "../lib/api";
import type { Analysis } from "../types/api";

interface UploadPanelProps {
  projectId: string | null;
  onAnalysisComplete: (analysis: Analysis) => void;
}

type Stage = "idle" | "uploading" | "analyzing" | "done" | "error";

const ACCEPTED = ".pdf,.docx,.txt";

export function UploadPanel({ projectId, onAnalysisComplete }: UploadPanelProps) {
  const [stage, setStage] = useState<Stage>("idle");
  const [progress, setProgress] = useState(0);
  const [fileName, setFileName] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  async function handleFile(file: File) {
    if (!projectId) {
      setError("Create or select a project before uploading a specification.");
      setStage("error");
      return;
    }
    setError(null);
    setFileName(file.name);
    setStage("uploading");
    setProgress(0);

    try {
      const document = await api.uploadDocument(projectId, file, setProgress);
      setStage("analyzing");
      const analysis = await api.runAnalysis(document.id);
      setStage("done");
      onAnalysisComplete(analysis);
    } catch (err) {
      setError(extractErrorMessage(err));
      setStage("error");
    }
  }

  function onDrop(event: React.DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragOver(false);
    const file = event.dataTransfer.files?.[0];
    if (file) void handleFile(file);
  }

  const isBusy = stage === "uploading" || stage === "analyzing";

  return (
    <div className="card p-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-semibold text-white">Upload a specification</h2>
          <p className="mt-0.5 text-sm text-slate-400">PDF, DOCX, or TXT — the Design Review Board reads it before a single line of code is written.</p>
        </div>
        <UploadCloud className="text-brand-indigo" size={22} />
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={onDrop}
        onClick={() => !isBusy && inputRef.current?.click()}
        className={`mt-5 flex cursor-pointer flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed
          px-6 py-10 text-center transition-colors
          ${dragOver ? "border-brand-indigo bg-brand-indigo/5" : "border-canvas-border hover:border-brand-indigo/40"}
          ${isBusy ? "pointer-events-none opacity-70" : ""}`}
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED}
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void handleFile(file);
            e.target.value = "";
          }}
        />

        {stage === "idle" || stage === "error" ? (
          <>
            <div className="rounded-full bg-brand-gradient-soft p-3">
              <FileText className="text-brand-indigo" size={24} />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-200">Drag &amp; drop, or click to browse</p>
              <p className="mt-1 text-xs text-slate-500">Supported formats: .pdf · .docx · .txt</p>
            </div>
          </>
        ) : stage === "uploading" ? (
          <>
            <Loader2 className="animate-spin text-brand-indigo" size={28} />
            <div className="w-full max-w-xs">
              <p className="text-sm font-medium text-slate-200">Uploading {fileName}…</p>
              <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-canvas-border">
                <div className="h-full rounded-full bg-brand-gradient transition-all" style={{ width: `${progress}%` }} />
              </div>
            </div>
          </>
        ) : stage === "analyzing" ? (
          <>
            <Loader2 className="animate-spin text-brand-purple" size={28} />
            <div>
              <p className="text-sm font-medium text-slate-200">Design Review Board is reasoning over {fileName}…</p>
              <p className="mt-1 text-xs text-slate-500">
                Requirement → Security → Scalability agents are grounding findings via Foundry IQ, then the Judge is synthesizing a verdict.
              </p>
            </div>
          </>
        ) : (
          <>
            <div className="rounded-full bg-risk-low/10 p-3">
              <ShieldCheck className="text-risk-low" size={24} />
            </div>
            <p className="text-sm font-medium text-slate-200">Analysis complete for {fileName}</p>
            <p className="text-xs text-slate-500">Scroll down to review the board's findings, or upload another spec.</p>
          </>
        )}
      </div>

      {error && (
        <p className="mt-3 rounded-lg border border-risk-critical/30 bg-risk-critical/10 px-3 py-2 text-sm text-risk-critical">
          {error}
        </p>
      )}
    </div>
  );
}

function extractErrorMessage(err: unknown): string {
  if (err && typeof err === "object" && "response" in err) {
    const response = (err as { response?: { data?: { detail?: string } } }).response;
    if (response?.data?.detail) return response.data.detail;
  }
  if (err instanceof Error) return err.message;
  return "Something went wrong while processing this document.";
}
