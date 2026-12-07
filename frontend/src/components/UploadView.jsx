import React, { useState } from 'react';
import { UploadCloud, FileCode, Sparkles, ArrowRight, Network, Trash2, FolderOpen } from 'lucide-react';

export default function UploadView({
  onUploadCustom,
  onReloadSample,
  projects = [],
  onSelectProject,
  onDeleteProject,
  loading,
}) {
  const [projectName, setProjectName] = useState('Custom Architecture Project');
  const [reqFile, setReqFile] = useState(null);
  const [archFile, setArchFile] = useState(null);
  const [arxmlFile, setArxmlFile] = useState(null);
  const [codeFiles, setCodeFiles] = useState([]);

  const handleCustomUpload = (e) => {
    e.preventDefault();
    onUploadCustom({ projectName, reqFile, archFile, arxmlFile, codeFiles });
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div className="glass-panel p-6 border-sky-500/30 bg-gradient-to-r from-sky-950/30 via-slate-900/60 to-purple-950/30 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-white mb-1">Project & Multi-Artifact Upload Center</h2>
          <p className="text-xs text-slate-400">
            Upload Requirements (PDF/DOCX/MD/TXT), Architecture (JSON/Draw.io/SVG/PNG), AUTOSAR ARXML, and Source Code (.c/.cpp/.py/.java/.js/.zip).
          </p>
        </div>
        <button
          onClick={onReloadSample}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-sky-500 to-indigo-600 hover:from-sky-400 hover:to-indigo-500 text-white text-xs font-bold shadow-lg shadow-sky-500/25 transition shrink-0"
        >
          <Sparkles className="w-4 h-4 text-sky-200" />
          <span>Load Automotive Sample Dataset</span>
        </button>
      </div>

      <form onSubmit={handleCustomUpload} className="space-y-5">
        <div className="glass-panel p-5">
          <label className="block text-xs font-bold text-slate-300 mb-2">Project Name</label>
          <input
            type="text"
            value={projectName}
            onChange={(e) => setProjectName(e.target.value)}
            placeholder="e.g. EV Battery Management Review"
            className="glass-input w-full md:w-1/2 px-3.5 py-2 text-xs"
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* 1. Requirements */}
          <div className="glass-panel p-5 space-y-4 flex flex-col justify-between">
            <div>
              <div className="flex items-center gap-2 mb-2 text-sky-400">
                <FileCode className="w-5 h-5" />
                <h3 className="text-sm font-bold text-slate-200">1. Requirements</h3>
              </div>
              <p className="text-xs text-slate-400 mb-3">PDF (.pdf), Word (.docx), Markdown (.md), JSON, or TXT.</p>
            </div>
            <div className="border-2 border-dashed border-slate-700/80 rounded-xl p-4 text-center hover:border-sky-500/50 transition bg-slate-950/30">
              <UploadCloud className="w-7 h-7 mx-auto text-slate-500 mb-2" />
              <input
                type="file"
                accept=".md,.txt,.pdf,.docx,.json"
                onChange={(e) => setReqFile(e.target.files[0])}
                className="w-full text-[11px] text-slate-400 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-[11px] file:font-semibold file:bg-sky-500/10 file:text-sky-300"
              />
              {reqFile && <span className="text-[11px] text-emerald-400 block mt-2 truncate">{reqFile.name}</span>}
            </div>
          </div>

          {/* 2. Architecture Diagram */}
          <div className="glass-panel p-5 space-y-4 flex flex-col justify-between">
            <div>
              <div className="flex items-center gap-2 mb-2 text-amber-400">
                <Network className="w-5 h-5" />
                <h3 className="text-sm font-bold text-slate-200">2. Architecture</h3>
              </div>
              <p className="text-xs text-slate-400 mb-3">Topology JSON, Draw.io (.drawio/.xml), SVG, PNG/JPG, or arrow text.</p>
            </div>
            <div className="border-2 border-dashed border-slate-700/80 rounded-xl p-4 text-center hover:border-amber-500/50 transition bg-slate-950/30">
              <UploadCloud className="w-7 h-7 mx-auto text-slate-500 mb-2" />
              <input
                type="file"
                accept=".json,.drawio,.xml,.svg,.png,.jpg,.jpeg,.txt"
                onChange={(e) => setArchFile(e.target.files[0])}
                className="w-full text-[11px] text-slate-400 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-[11px] file:font-semibold file:bg-amber-500/10 file:text-amber-300"
              />
              {archFile && <span className="text-[11px] text-emerald-400 block mt-2 truncate">{archFile.name}</span>}
            </div>
          </div>

          {/* 3. AUTOSAR ARXML */}
          <div className="glass-panel p-5 space-y-4 flex flex-col justify-between">
            <div>
              <div className="flex items-center gap-2 mb-2 text-purple-400">
                <FileCode className="w-5 h-5" />
                <h3 className="text-sm font-bold text-slate-200">3. AUTOSAR ARXML</h3>
              </div>
              <p className="text-xs text-slate-400 mb-3">AUTOSAR R4.0+ XML (.arxml) SWCs, ports, interfaces & runnables.</p>
            </div>
            <div className="border-2 border-dashed border-slate-700/80 rounded-xl p-4 text-center hover:border-purple-500/50 transition bg-slate-950/30">
              <UploadCloud className="w-7 h-7 mx-auto text-slate-500 mb-2" />
              <input
                type="file"
                accept=".arxml,.xml"
                onChange={(e) => setArxmlFile(e.target.files[0])}
                className="w-full text-[11px] text-slate-400 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-[11px] file:font-semibold file:bg-purple-500/10 file:text-purple-300"
              />
              {arxmlFile && <span className="text-[11px] text-emerald-400 block mt-2 truncate">{arxmlFile.name}</span>}
            </div>
          </div>

          {/* 4. Source Code */}
          <div className="glass-panel p-5 space-y-4 flex flex-col justify-between">
            <div>
              <div className="flex items-center gap-2 mb-2 text-emerald-400">
                <FileCode className="w-5 h-5" />
                <h3 className="text-sm font-bold text-slate-200">4. Source Code</h3>
              </div>
              <p className="text-xs text-slate-400 mb-3">Multi-file (.c, .cpp, .py, .java, .js, .ts) or .zip repository archive.</p>
            </div>
            <div className="border-2 border-dashed border-slate-700/80 rounded-xl p-4 text-center hover:border-emerald-500/50 transition bg-slate-950/30">
              <UploadCloud className="w-7 h-7 mx-auto text-slate-500 mb-2" />
              <input
                type="file"
                multiple
                accept=".c,.h,.cpp,.hpp,.py,.java,.js,.jsx,.ts,.tsx,.zip"
                onChange={(e) => setCodeFiles(Array.from(e.target.files || []))}
                className="w-full text-[11px] text-slate-400 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-[11px] file:font-semibold file:bg-emerald-500/10 file:text-emerald-300"
              />
              {codeFiles.length > 0 && (
                <span className="text-[11px] text-emerald-400 block mt-2">
                  {codeFiles.length} file(s): {codeFiles.map((f) => f.name).join(', ')}
                </span>
              )}
            </div>
          </div>
        </div>

        <div className="text-right">
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2.5 rounded-xl bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold text-xs shadow-lg shadow-sky-500/20 transition inline-flex items-center gap-2"
          >
            <span>{loading ? 'Analyzing Artifacts...' : 'Run Complete Architecture Analysis'}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </form>

      {/* Saved Projects Registry */}
      {projects.length > 0 && (
        <div className="glass-panel p-5 space-y-4">
          <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider">Saved Projects ({projects.length})</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {projects.map((proj) => (
              <div key={proj.id} className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 flex flex-col justify-between gap-3 text-xs">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-white truncate">{proj.name}</span>
                    <span className="font-mono text-sky-400 font-bold">{proj.health_score ?? '--'}/100</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1">
                    {proj.requirements_count} Reqs · {proj.findings_count} Findings · {proj.status}
                  </p>
                </div>
                <div className="flex items-center justify-between pt-2 border-t border-slate-800">
                  <button
                    type="button"
                    onClick={() => onSelectProject(proj.id)}
                    className="flex items-center gap-1.5 text-sky-400 hover:text-sky-300 font-semibold"
                  >
                    <FolderOpen className="w-3.5 h-3.5" /> Open Project
                  </button>
                  <button
                    type="button"
                    onClick={() => onDeleteProject(proj.id)}
                    className="flex items-center gap-1 text-rose-400 hover:text-rose-300"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
