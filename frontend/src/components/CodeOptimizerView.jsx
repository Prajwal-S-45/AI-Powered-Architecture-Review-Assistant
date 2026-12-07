import React, { useState } from 'react';
import { Code, Sparkles, AlertTriangle } from 'lucide-react';

export default function CodeOptimizerView({ codeFiles }) {
  const [selectedFileIndex, setSelectedFileIndex] = useState(0);
  const [viewMode, setViewMode] = useState('split'); // split | diff

  if (!codeFiles || codeFiles.length === 0) {
    return <div className="glass-panel p-8 text-center text-slate-400 text-xs">No source code files analyzed yet. Upload C, C++, Python, Java, or JS/TS files.</div>;
  }

  const safeIndex = Math.min(selectedFileIndex, codeFiles.length - 1);
  const currentFile = codeFiles[safeIndex];
  const { filename, content, analysis } = currentFile;
  const { findings = [], complexity_score, optimized_code_snippet, functions = [] } = analysis;

  const lines = (content || '').split('\n');
  const findingsByLine = {};
  findings.forEach((f) => {
    if (f.line_number) {
      findingsByLine[f.line_number] = findingsByLine[f.line_number] || [];
      findingsByLine[f.line_number].push(f);
    }
  });

  return (
    <div className="space-y-6">
      <div className="glass-panel p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 flex-wrap">
          <Code className="w-5 h-5 text-sky-400" />
          {codeFiles.map((f, idx) => (
            <button
              key={f.filename}
              onClick={() => setSelectedFileIndex(idx)}
              className={`px-3 py-1.5 rounded-lg text-xs font-mono font-semibold transition ${
                safeIndex === idx
                  ? 'bg-sky-500/20 text-sky-300 border border-sky-500/40 shadow-sm'
                  : 'text-slate-400 hover:bg-slate-800/40'
              }`}
            >
              {f.filename}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-4 text-xs">
          <span className="text-slate-400">Functions: <strong className="text-sky-300 font-mono">{functions.length}</strong></span>
          <span className="text-slate-400">Complexity: <strong className="text-amber-400 font-mono">{complexity_score}</strong></span>
          <span className="text-slate-400">Findings: <strong className="text-rose-400 font-mono">{findings.length}</strong></span>
          <div className="flex rounded-lg overflow-hidden border border-slate-700">
            <button
              onClick={() => setViewMode('split')}
              className={`px-2.5 py-1 text-[11px] ${viewMode === 'split' ? 'bg-sky-500/20 text-sky-300' : 'text-slate-400'}`}
            >
              Side-by-Side
            </button>
            <button
              onClick={() => setViewMode('diff')}
              className={`px-2.5 py-1 text-[11px] ${viewMode === 'diff' ? 'bg-sky-500/20 text-sky-300' : 'text-slate-400'}`}
            >
              Unified Diff
            </button>
          </div>
        </div>
      </div>

      {viewMode === 'split' ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="glass-panel p-5 space-y-3 border-rose-500/20">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2">
              <h4 className="text-xs font-bold text-slate-200 flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-rose-500 animate-pulse" />
                <span>Original Source ({filename}) — Line-Level Highlights</span>
              </h4>
              <span className="text-[10px] text-rose-400 bg-rose-500/10 px-2 py-0.5 rounded font-mono border border-rose-500/20">
                {findings.length} Issues
              </span>
            </div>

            <div className="rounded-xl bg-[#05080e] border border-slate-800 font-mono text-[11px] overflow-auto max-h-[430px]">
              {lines.map((lineText, idx) => {
                const lineNo = idx + 1;
                const lineFindings = findingsByLine[lineNo];
                return (
                  <div
                    key={lineNo}
                    className={`flex items-start px-3 py-0.5 ${
                      lineFindings ? 'bg-rose-500/10 border-l-2 border-rose-500' : 'hover:bg-slate-900/40'
                    }`}
                  >
                    <span className="w-9 shrink-0 text-slate-600 select-none text-right pr-3">{lineNo}</span>
                    <div className="flex-1 whitespace-pre text-slate-300">
                      {lineText || ' '}
                      {lineFindings && lineFindings.map((lf) => (
                        <span
                          key={lf.id}
                          className="ml-3 inline-flex items-center gap-1 px-1.5 py-0.2 rounded bg-rose-500/20 text-rose-300 text-[10px] border border-rose-500/30"
                        >
                          <AlertTriangle className="w-2.5 h-2.5" /> {lf.id}: {lf.title}
                        </span>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="glass-panel p-5 space-y-3 border-emerald-500/30 bg-emerald-950/10">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2">
              <h4 className="text-xs font-bold text-white flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-emerald-400" />
                <span>Suggested Optimization & Remediation</span>
              </h4>
              <span className="text-[10px] text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded font-mono border border-emerald-500/20">
                Target Refactor
              </span>
            </div>

            <pre className="p-4 rounded-xl bg-[#05080e] border border-emerald-500/30 text-emerald-300 font-mono text-[11px] overflow-auto leading-relaxed max-h-[430px] select-text">
              {optimized_code_snippet}
            </pre>
          </div>
        </div>
      ) : (
        <div className="glass-panel p-5 space-y-3">
          <h4 className="text-xs font-bold text-white">Before / After Remediation Diff ({filename})</h4>
          <div className="rounded-xl bg-[#05080e] border border-slate-800 font-mono text-[11px] overflow-auto max-h-[450px] p-4 space-y-1">
            {lines.map((ln, idx) => (
              <div key={`old-${idx}`} className={findingsByLine[idx + 1] ? 'text-rose-300 bg-rose-500/10 px-2' : 'text-slate-500 px-2'}>
                {findingsByLine[idx + 1] ? `- ${ln}` : `  ${ln}`}
              </div>
            ))}
            <div className="border-t border-slate-700 my-2 pt-2 text-sky-400">@@ Suggested Replacement @@</div>
            {(optimized_code_snippet || '').split('\n').map((ln, idx) => (
              <div key={`new-${idx}`} className="text-emerald-300 bg-emerald-500/10 px-2">+ {ln}</div>
            ))}
          </div>
        </div>
      )}

      <div className="glass-panel p-5 space-y-3">
        <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider">Static Code Findings for {filename}</h4>
        {findings.length === 0 ? (
          <p className="text-xs text-emerald-400">No static CPU, RAM, or Security issues detected in {filename}.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {findings.map((finding) => (
              <div key={finding.id} className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-2 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-rose-300">{finding.title}</span>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-rose-500/20 text-rose-200 border border-rose-500/30 shrink-0">
                    {finding.category} · {finding.severity}
                  </span>
                </div>
                <p className="text-slate-400 text-[11px]">{finding.description}</p>
                <div className="p-2 rounded bg-slate-950/80 font-mono text-[10px] text-amber-300 border border-amber-500/20">
                  Evidence: {finding.evidence}
                </div>
                <div className="text-[11px] text-emerald-400">
                  <strong>Fix:</strong> {finding.recommendation}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
