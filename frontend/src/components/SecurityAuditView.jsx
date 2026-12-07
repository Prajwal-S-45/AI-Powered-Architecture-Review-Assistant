import React, { useState } from 'react';
import { ShieldAlert, ShieldCheck, Search } from 'lucide-react';

export default function SecurityAuditView({ findings }) {
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [query, setQuery] = useState('');

  if (!findings) return <div className="p-8 text-center text-slate-400">Loading findings...</div>;

  const categories = ['ALL', ...new Set(findings.map((f) => f.category))];
  const severities = ['ALL', 'Critical', 'High', 'Medium', 'Low'];

  const filtered = findings.filter((f) => {
    const okCat = categoryFilter === 'ALL' || f.category === categoryFilter;
    const okSev = severityFilter === 'ALL' || f.severity === severityFilter;
    const q = query.toLowerCase();
    const okQ = !q || f.title.toLowerCase().includes(q) || f.description.toLowerCase().includes(q) || f.affected_component.toLowerCase().includes(q);
    return okCat && okSev && okQ;
  });

  return (
    <div className="space-y-6">
      <div className="glass-panel p-5 border-rose-500/30 bg-rose-950/10 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-rose-400" />
            <span>Findings Explorer — Security, Scalability, Performance, CPU & RAM</span>
          </h3>
          <p className="text-xs text-slate-400">Evidence-based findings with component locations, confidence scores, and remediations</p>
        </div>
        <span className="px-3 py-1 rounded bg-rose-500/20 text-rose-300 font-bold border border-rose-500/30 text-xs self-start md:self-auto">
          {filtered.length} / {findings.length} Findings
        </span>
      </div>

      {/* Filters */}
      <div className="glass-panel p-4 flex flex-col lg:flex-row gap-3 items-center justify-between">
        <div className="flex items-center gap-2 w-full lg:w-72">
          <Search className="w-4 h-4 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search findings or components..."
            className="glass-input px-3 py-1.5 text-xs w-full"
          />
        </div>

        <div className="flex flex-wrap gap-1.5 text-xs">
          {categories.map((cat) => (
            <button
              key={cat}
              onClick={() => setCategoryFilter(cat)}
              className={`px-2.5 py-1 rounded-lg transition ${
                categoryFilter === cat ? 'bg-sky-500/20 text-sky-300 border border-sky-500/40 font-semibold' : 'text-slate-400 hover:bg-slate-800/50'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap gap-1.5 text-xs">
          {severities.map((sev) => (
            <button
              key={sev}
              onClick={() => setSeverityFilter(sev)}
              className={`px-2.5 py-1 rounded-lg transition ${
                severityFilter === sev ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40 font-semibold' : 'text-slate-400 hover:bg-slate-800/50'
              }`}
            >
              {sev}
            </button>
          ))}
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="glass-panel p-8 text-center text-slate-400 text-xs">No findings match the current filters.</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {filtered.map((f, idx) => (
            <div key={`${f.id}-${idx}`} className="glass-panel p-5 space-y-3 border-slate-800 hover:border-slate-700 transition">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono text-slate-400">{f.id} · {f.category}</span>
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                  f.severity === 'Critical' ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' :
                  f.severity === 'High' ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30' :
                  'bg-sky-500/20 text-sky-300 border border-sky-500/30'
                }`}>
                  {f.severity}
                </span>
              </div>

              <h4 className="text-sm font-bold text-white">{f.title}</h4>
              <p className="text-xs text-slate-300 leading-relaxed">{f.description}</p>

              <div className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 space-y-1 font-mono text-[11px]">
                <div className="text-slate-400">Component: <span className="text-sky-300">{f.affected_component}</span></div>
                {f.related_requirement && <div className="text-slate-400">Requirement: <span className="text-purple-300">{f.related_requirement}</span></div>}
                <div className="text-amber-300">Evidence: {f.evidence}</div>
              </div>

              <div className="pt-2 text-xs text-emerald-400 flex items-start gap-1.5">
                <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                <div>
                  <strong>Mitigation ({Math.round((f.confidence || 0) * 100)}% confidence):</strong>
                  <p className="text-slate-300 text-[11px] mt-0.5">{f.recommendation}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
