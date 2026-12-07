import React from 'react';
import { Cloud, RefreshCw, Layers, FolderKanban } from 'lucide-react';

export default function Header({
  projectName,
  domain,
  projects = [],
  activeProjectId,
  onSelectProject,
  onReloadSample,
  loading,
}) {
  return (
    <header className="h-16 glass-panel rounded-none border-b border-slate-800/80 px-6 flex items-center justify-between sticky top-0 z-40 bg-[#090d16]/80 backdrop-blur-md">
      <div className="flex items-center gap-3">
        <div className="p-2 rounded-lg bg-sky-500/10 border border-sky-500/20 text-sky-400">
          <Layers className="w-5 h-5" />
        </div>
        <div>
          <h2 className="text-sm font-bold text-white tracking-wide">{projectName || 'Architecture Review Project'}</h2>
          <div className="flex items-center gap-2 text-[11px] text-slate-400">
            <span>Domain: <strong className="text-slate-200">{domain || 'Software & Embedded Architecture'}</strong></span>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {projects.length > 0 && (
          <div className="hidden lg:flex items-center gap-2 px-2.5 py-1 rounded-lg bg-slate-900/70 border border-slate-700/60 text-xs">
            <FolderKanban className="w-3.5 h-3.5 text-sky-400" />
            <select
              value={activeProjectId || ''}
              onChange={(e) => e.target.value && onSelectProject(e.target.value)}
              className="bg-transparent text-slate-200 text-xs focus:outline-none cursor-pointer"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id} className="bg-slate-900 text-slate-200">
                  {p.name} ({p.health_score ?? '--'}/100)
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-gradient-to-r from-purple-900/40 via-indigo-900/30 to-sky-900/40 border border-purple-500/30 text-purple-200 text-xs shadow-sm">
          <Cloud className="w-3.5 h-3.5 text-purple-400" />
          <span className="font-semibold text-[11px]">AWS Bedrock RAG Engine</span>
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
        </div>

        <button
          onClick={onReloadSample}
          disabled={loading}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-sky-500/10 hover:bg-sky-500/20 border border-sky-500/30 text-sky-300 text-xs font-semibold transition duration-200"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Load Sample ABCS</span>
        </button>
      </div>
    </header>
  );
}
