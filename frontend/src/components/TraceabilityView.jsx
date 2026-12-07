import React, { useState } from 'react';
import { GitMerge, CheckCircle, AlertTriangle, XCircle, HelpCircle, ArrowRight } from 'lucide-react';

export default function TraceabilityView({ traceabilityMatrix }) {
  const [filterStatus, setFilterStatus] = useState('ALL');
  const [selectedLink, setSelectedLink] = useState(null);

  if (!traceabilityMatrix || traceabilityMatrix.length === 0) {
    return <div className="glass-panel p-8 text-center text-slate-400 text-xs">No traceability links computed. Upload requirements and artifacts to build traceability.</div>;
  }

  const filtered = traceabilityMatrix.filter((m) => filterStatus === 'ALL' || m.status === filterStatus);
  const activeChain = selectedLink || filtered[0] || traceabilityMatrix[0];

  const getStatusBadge = (status) => {
    switch (status) {
      case 'IMPLEMENTED':
        return <span className="flex items-center gap-1 text-[10px] font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/30"><CheckCircle className="w-3 h-3" /> IMPLEMENTED</span>;
      case 'PARTIALLY_IMPLEMENTED':
        return <span className="flex items-center gap-1 text-[10px] font-bold text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/30"><AlertTriangle className="w-3 h-3" /> PARTIAL</span>;
      case 'NOT_IMPLEMENTED':
        return <span className="flex items-center gap-1 text-[10px] font-bold text-rose-400 bg-rose-500/10 px-2 py-0.5 rounded border border-rose-500/30"><XCircle className="w-3 h-3" /> NOT IMPLEMENTED</span>;
      default:
        return <span className="flex items-center gap-1 text-[10px] font-bold text-slate-400 bg-slate-500/10 px-2 py-0.5 rounded border border-slate-500/30"><HelpCircle className="w-3 h-3" /> UNCERTAIN</span>;
    }
  };

  return (
    <div className="space-y-6">
      <div className="glass-panel p-5 border-sky-500/30 flex flex-col md:flex-row items-center justify-between gap-4">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <GitMerge className="w-4 h-4 text-sky-400" />
            <span>Semantic Requirement-to-Code Traceability</span>
          </h3>
          <p className="text-xs text-slate-400">Click any row to inspect the full Requirement → Architecture → ARXML → Code chain</p>
        </div>

        <div className="flex items-center gap-1 flex-wrap text-xs">
          {['ALL', 'IMPLEMENTED', 'PARTIALLY_IMPLEMENTED', 'NOT_IMPLEMENTED', 'UNCERTAIN'].map((st) => (
            <button
              key={st}
              onClick={() => setFilterStatus(st)}
              className={`px-2.5 py-1 rounded-lg font-medium transition ${
                filterStatus === st ? 'bg-sky-500/20 text-sky-300 border border-sky-500/40 font-semibold' : 'text-slate-400 hover:bg-slate-800/40'
              }`}
            >
              {st.replace('_', ' ')}
            </button>
          ))}
        </div>
      </div>

      {/* Interactive Chain Visualizer for Active Requirement */}
      {activeChain && (
        <div className="glass-panel p-5 border-purple-500/20 bg-slate-950/60 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-purple-300 uppercase tracking-wider">
              Traceability Chain: {activeChain.requirement_id} (Confidence {Math.round((activeChain.confidence || 0) * 100)}%)
            </span>
            {getStatusBadge(activeChain.status)}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-7 items-center gap-2 text-xs">
            <div className="md:col-span-1 p-3 rounded-xl bg-sky-500/10 border border-sky-500/30">
              <div className="text-[10px] text-sky-400 font-bold">Requirement</div>
              <div className="font-mono text-white font-bold mt-0.5">{activeChain.requirement_id}</div>
            </div>
            <ArrowRight className="w-4 h-4 text-slate-500 mx-auto hidden md:block" />
            <div className="md:col-span-1 p-3 rounded-xl bg-amber-500/10 border border-amber-500/30">
              <div className="text-[10px] text-amber-400 font-bold">Architecture</div>
              <div className="text-slate-200 truncate mt-0.5">{activeChain.architecture_component || 'Unmapped'}</div>
            </div>
            <ArrowRight className="w-4 h-4 text-slate-500 mx-auto hidden md:block" />
            <div className="md:col-span-1 p-3 rounded-xl bg-purple-500/10 border border-purple-500/30">
              <div className="text-[10px] text-purple-400 font-bold">ARXML Entity</div>
              <div className="font-mono text-slate-200 truncate mt-0.5">{activeChain.arxml_entity || 'Unmapped'}</div>
            </div>
            <ArrowRight className="w-4 h-4 text-slate-500 mx-auto hidden md:block" />
            <div className="md:col-span-1 p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30">
              <div className="text-[10px] text-emerald-400 font-bold">Source Symbol</div>
              <div className="font-mono text-slate-200 truncate mt-0.5">
                {activeChain.source_file ? `${activeChain.source_file}::${activeChain.function_symbol}` : 'Unmapped'}
              </div>
            </div>
          </div>
          {activeChain.gap_reason && (
            <p className="text-[11px] text-amber-300 pt-1">Gap Analysis: {activeChain.gap_reason}</p>
          )}
        </div>
      )}

      <div className="glass-panel overflow-x-auto">
        <table className="w-full text-left text-xs text-slate-300">
          <thead className="bg-slate-900/80 text-slate-400 border-b border-slate-800 uppercase tracking-wider text-[10px] font-semibold">
            <tr>
              <th className="py-3 px-4">Req ID</th>
              <th className="py-3 px-4">Architecture Node</th>
              <th className="py-3 px-4">ARXML Entity</th>
              <th className="py-3 px-4">Source Symbol</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4">Confidence</th>
              <th className="py-3 px-4">Gap / Evidence</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {filtered.map((item, idx) => (
              <tr
                key={idx}
                onClick={() => setSelectedLink(item)}
                className={`cursor-pointer transition ${
                  activeChain?.requirement_id === item.requirement_id ? 'bg-sky-500/10' : 'hover:bg-slate-900/40'
                }`}
              >
                <td className="py-3.5 px-4 font-mono font-bold text-sky-400 whitespace-nowrap">{item.requirement_id}</td>
                <td className="py-3.5 px-4 font-semibold text-slate-200">{item.architecture_component || 'N/A'}</td>
                <td className="py-3.5 px-4 font-mono text-[11px] text-purple-300">{item.arxml_entity || 'N/A'}</td>
                <td className="py-3.5 px-4 font-mono text-[11px] text-emerald-300">
                  {item.source_file ? `${item.source_file}::${item.function_symbol}` : 'N/A'}
                </td>
                <td className="py-3.5 px-4 whitespace-nowrap">{getStatusBadge(item.status)}</td>
                <td className="py-3.5 px-4 font-mono text-slate-300">{Math.round((item.confidence || 0) * 100)}%</td>
                <td className="py-3.5 px-4 text-slate-400 text-[11px] max-w-xs">
                  {item.gap_reason ? <span className="text-amber-300">{item.gap_reason}</span> : <span className="text-emerald-400">Verified in code.</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
