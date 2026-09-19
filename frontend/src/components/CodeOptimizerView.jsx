import React, { useState } from 'react';
import { Code, Cpu, HardDrive, Sparkles, CheckCircle2, AlertTriangle, ArrowRight } from 'lucide-react';

export default function CodeOptimizerView({ codeFiles }) {
  const [selectedFileIndex, setSelectedFileIndex] = useState(0);

  if (!codeFiles || codeFiles.length === 0) {
    return <div className="p-8 text-center text-slate-400">No source code files analyzed.</div>;
  }

  const currentFile = codeFiles[selectedFileIndex];
  const { filename, content, analysis } = currentFile;
  const { findings, complexity_score, optimized_code_snippet } = analysis;

  return (
    <div className="space-y-6">
      {/* File Selector Header */}
      <div className="glass-panel p-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Code className="w-5 h-5 text-sky-400" />
          <div className="flex items-center gap-2">
            {codeFiles.map((f, idx) => (
              <button
                key={f.filename}
                onClick={() => setSelectedFileIndex(idx)}
                className={`px-3 py-1.5 rounded-lg text-xs font-mono font-semibold transition ${
                  selectedFileIndex === idx
                    ? 'bg-sky-500/20 text-sky-300 border border-sky-500/40 shadow-sm'
                    : 'text-slate-400 hover:bg-slate-800/40'
                }`}
              >
                {f.filename}
              </button>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-3 text-xs">
          <span className="text-slate-400">Time Complexity: <strong className="text-amber-400 font-mono">{complexity_score}</strong></span>
          <span className="text-slate-400">Findings: <strong className="text-rose-400 font-mono">{findings.length} detected</strong></span>
        </div>
      </div>

      {/* Code Editor & Optimizer Dual Pane */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Original Code with Inline Finding Annotations */}
        <div className="glass-panel p-5 space-y-3 border-rose-500/20">
          <div className="flex items-center justify-between border-b border-slate-800 pb-2">
            <h4 className="text-xs font-bold text-slate-200 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-rose-500 animate-pulse" />
              <span>Original Source Code ({filename})</span>
            </h4>
            <span className="text-[10px] text-rose-400 bg-rose-500/10 px-2 py-0.5 rounded font-mono border border-rose-500/20">
              Issues Detected
            </span>
          </div>

          <pre className="p-4 rounded-xl bg-[#05080e] border border-slate-800 text-slate-300 font-mono text-[11px] overflow-x-auto leading-relaxed max-h-[420px] select-text">
            {content}
          </pre>
        </div>

        {/* Refactored Optimized Code Snippet */}
        <div className="glass-panel p-5 space-y-3 border-emerald-500/30 bg-emerald-950/10">
          <div className="flex items-center justify-between border-b border-slate-800 pb-2">
            <h4 className="text-xs font-bold text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-emerald-400" />
              <span>AI Refactored Code (CPU O(N) & Static RAM)</span>
            </h4>
            <span className="text-[10px] text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded font-mono border border-emerald-500/20">
              Zero Heap / Ultra Low Latency
            </span>
          </div>

          <pre className="p-4 rounded-xl bg-[#05080e] border border-emerald-500/30 text-emerald-300 font-mono text-[11px] overflow-x-auto leading-relaxed max-h-[420px] select-text">
            {optimized_code_snippet || "// Code optimization suggestions loading..."}
          </pre>
        </div>
      </div>

      {/* Code Findings Breakdown */}
      <div className="glass-panel p-5 space-y-3">
        <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider">Static Code Findings for {filename}</h4>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {findings.map((finding) => (
            <div key={finding.id} className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-bold text-rose-300">{finding.title}</span>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-rose-500/20 text-rose-200 border border-rose-500/30">
                  {finding.category} Risk
                </span>
              </div>
              <p className="text-slate-400 text-[11px]">{finding.description}</p>
              <div className="p-2 rounded bg-slate-950/80 font-mono text-[10px] text-amber-300 border border-amber-500/20">
                Evidence: {finding.evidence}
              </div>
              <div className="text-[11px] text-emerald-400">
                👉 <strong>Fix:</strong> {finding.recommendation}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
