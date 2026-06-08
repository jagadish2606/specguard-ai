import { useState } from "react";
import { ChevronDown, FolderGit2, Plus } from "lucide-react";
import clsx from "clsx";
import type { Project } from "../types/api";

interface ProjectSwitcherProps {
  projects: Project[];
  selectedId: string | null;
  onSelect: (projectId: string) => void;
  onCreate: (name: string, description: string) => Promise<void>;
}

export function ProjectSwitcher({ projects, selectedId, onSelect, onCreate }: ProjectSwitcherProps) {
  const [open, setOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const selected = projects.find((p) => p.id === selectedId) ?? null;

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setSubmitting(true);
    try {
      await onCreate(name.trim(), description.trim());
      setName("");
      setDescription("");
      setCreating(false);
      setOpen(false);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="relative">
      <button
        onClick={() => setOpen((v) => !v)}
        className="btn-secondary min-w-[220px] justify-between"
      >
        <span className="flex items-center gap-2 truncate">
          <FolderGit2 size={16} className="text-brand-indigo" />
          <span className="truncate">{selected ? selected.name : "Select a project"}</span>
        </span>
        <ChevronDown size={16} className={clsx("transition-transform", open && "rotate-180")} />
      </button>

      {open && (
        <div className="absolute right-0 z-20 mt-2 w-80 rounded-xl border border-canvas-border bg-canvas-raised p-2 shadow-2xl shadow-black/40">
          <div className="max-h-56 space-y-1 overflow-y-auto scrollbar-thin">
            {projects.length === 0 && <p className="px-3 py-4 text-center text-sm text-slate-500">No projects yet.</p>}
            {projects.map((project) => (
              <button
                key={project.id}
                onClick={() => {
                  onSelect(project.id);
                  setOpen(false);
                }}
                className={clsx(
                  "w-full rounded-lg px-3 py-2 text-left text-sm transition-colors",
                  project.id === selectedId ? "bg-brand-indigo/15 text-white" : "text-slate-300 hover:bg-white/5",
                )}
              >
                <p className="font-medium">{project.name}</p>
                {project.description && <p className="truncate text-xs text-slate-500">{project.description}</p>}
              </button>
            ))}
          </div>

          <div className="mt-2 border-t border-canvas-border pt-2">
            {!creating ? (
              <button
                onClick={() => setCreating(true)}
                className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium text-brand-indigo hover:bg-brand-indigo/10"
              >
                <Plus size={15} /> New project
              </button>
            ) : (
              <form onSubmit={handleCreate} className="space-y-2 px-1 py-1">
                <input
                  autoFocus
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Project name"
                  className="w-full rounded-lg border border-canvas-border bg-canvas px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:border-brand-indigo focus:outline-none"
                />
                <input
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Description (optional)"
                  className="w-full rounded-lg border border-canvas-border bg-canvas px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:border-brand-indigo focus:outline-none"
                />
                <div className="flex gap-2">
                  <button type="submit" disabled={submitting || !name.trim()} className="btn-primary flex-1 py-2 text-xs">
                    {submitting ? "Creating…" : "Create"}
                  </button>
                  <button type="button" onClick={() => setCreating(false)} className="btn-secondary px-3 py-2 text-xs">
                    Cancel
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
