import React from 'react';
import { FileCheck, Download, Printer } from 'lucide-react';

export default function ReportView({ data }) {
  if (!data) return <div className="p-8 text-center text-slate-400">Loading audit report data...</div>;

  const {
    project_name,
    health_score,
    requirements = [],
    arxml_components = [],
    code_files = [],
    findings = [],
    traceability_matrix = [],
  } = data;

  const handleDownloadJson = () => {
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${(project_name || 'architecture-review').toLowerCase().replace(/[^a-z0-9]+/g, '-')}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDownloadMarkdown = () => {
    const lines = [
      `# Architecture Review Report: ${project_name}`,
      `- **Health Score:** ${health_score}/100`,
      `- **Requirements:** ${requirements.length}`,
      `- **ARXML Components:** ${arxml_components.length}`,
      `- **Code Files:** ${code_files.length}`,
      `- **Findings:** ${findings.length}`,
      '',
      '## Findings',
      ...findings.map((f) => `- **[${f.severity}] ${f.id}: ${f.title}** (\`${f.affected_component}\`) — ${f.recommendation} | Evidence: \`${f.evidence}\``),
      '',
      '## Traceability',
      ...traceability_matrix.map((t) => `- \`${t.requirement_id}\` → **${t.status}** (${t.source_file || 'N/A'}::${t.function_symbol || 'N/A'})`),
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${(project_name || 'architecture-review').toLowerCase().replace(/[^a-z0-9]+/g, '-')}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="glass-panel p-5 flex flex-wrap items-center justify-between gap-3 border-sky-500/30">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <FileCheck className="w-5 h-5 text-sky-400" />
            <span>Evidence-Based Engineering Audit Report</span>
          </h3>
          <p className="text-xs text-slate-400">Generated dynamically from parsed project artifacts and static/graph analyzers</p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleDownloadMarkdown}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs font-bold hover:bg-emerald-500/20 transition"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export .MD</span>
          </button>
          <button
            onClick={handleDownloadJson}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-purple-500/10 border border-purple-500/30 text-purple-300 text-xs font-bold hover:bg-purple-500/20 transition"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export .JSON</span>
          </button>
          <button
            onClick={() => window.print()}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-sky-500/10 border border-sky-500/30 text-sky-300 text-xs font-bold hover:bg-sky-500/20 transition"
          >
            <Printer className="w-3.5 h-3.5" />
            <span>Print / PDF</span>
          </button>
        </div>
      </div>

      <div className="glass-panel p-8 space-y-8 bg-slate-950/80 border-slate-800 text-slate-200 printable-area">
        <div className="border-b border-slate-800 pb-6 flex justify-between items-start">
          <div>
            <h1 className="text-xl font-extrabold text-white tracking-tight">{project_name}</h1>
            <p className="text-xs text-sky-400 mt-1">Cross-Artifact System Compliance & Optimization Report</p>
          </div>
          <div className="text-right">
            <div className="text-2xl font-bold text-emerald-400 font-mono">{health_score} / 100</div>
            <div className="text-[10px] text-slate-400 uppercase tracking-wider font-semibold">Health Score Index</div>
          </div>
        </div>

        <div className="space-y-3">
          <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider border-b border-slate-800/80 pb-1">
            1. Executive Summary & Audit Scope
          </h2>
          <p className="text-xs text-slate-300 leading-relaxed">
            The platform evaluated <strong>{requirements.length} requirement(s)</strong>,{' '}
            <strong>{arxml_components.length} AUTOSAR ARXML component(s)</strong>, and{' '}
            <strong>{code_files.length} source code module(s)</strong>. A total of{' '}
            <strong>{findings.length} finding(s)</strong> were identified across CPU, RAM, Security, Scalability, Performance, and Code Quality.
          </p>
        </div>

        <div className="space-y-3">
          <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider border-b border-slate-800/80 pb-1">
            2. Engineering Findings ({findings.length})
          </h2>
          <div className="space-y-3">
            {findings.map((f, idx) => (
              <div key={`${f.id}-${idx}`} className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 text-xs space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-white">{f.id}: {f.title}</span>
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                    f.severity === 'Critical' ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' : 'bg-amber-500/20 text-amber-300'
                  }`}>
                    {f.severity}
                  </span>
                </div>
                <p className="text-slate-400">{f.description}</p>
                <div className="text-sky-300 font-mono text-[11px]">Evidence: {f.evidence}</div>
                <div className="text-emerald-400 font-semibold">Recommendation: {f.recommendation}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-3">
          <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider border-b border-slate-800/80 pb-1">
            3. Requirement Implementation Traceability
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-center text-xs">
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-lg font-bold text-emerald-400">{traceability_matrix.filter((t) => t.status === 'IMPLEMENTED').length}</div>
              <div className="text-[10px] text-slate-400">Implemented</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-lg font-bold text-amber-400">{traceability_matrix.filter((t) => t.status === 'PARTIALLY_IMPLEMENTED').length}</div>
              <div className="text-[10px] text-slate-400">Partial</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-lg font-bold text-rose-400">{traceability_matrix.filter((t) => t.status === 'NOT_IMPLEMENTED').length}</div>
              <div className="text-[10px] text-slate-400">Not Implemented</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-lg font-bold text-slate-400">{traceability_matrix.filter((t) => t.status === 'UNCERTAIN').length}</div>
              <div className="text-[10px] text-slate-400">Uncertain</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
