import React, { useState } from 'react';
import { GitMerge, CheckCircle, AlertTriangle, XCircle, HelpCircle, ArrowRight } from 'lucide-react';

export default function TraceabilityView({ traceabilityMatrix }) {
  const [filterStatus, setFilterStatus] = useState('ALL');

  if (!traceabilityMatrix || traceabilityMatrix.length === 0) {
    return <div className="p-8 text-center text-slate-400">No traceability links computed.</div>;
  }

  const filtered = traceabilityMatrix.filter(m => filterStatus === 'ALL' || m.status === filterStatus);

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
      {/* Traceability Header */}
      <div className="glass-panel p-5 border-sky-500/30 flex flex-col md:flex-row items-center justify-between gap-4">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <GitMerge className="w-4 h-4 text-sky-400" />
            <span>Requirement-to-Code Traceability Matrix</span>
          </h3>
          <p className="text-xs text-slate-400">Connected Engineering Chain: Requirement → ECU → ARXML Runnable → Source Function</p>
        </div>

        {/* Filter Buttons */}
        <div className="flex items-center gap-1 text-xs">
          {['ALL', 'IMPLEMENTED', 'PARTIALLY_IMPLEMENTED', 'NOT_IMPLEMENTED', 'UNCERTAIN'].map(st => (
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

      {/* Traceability Matrix Table */}
      <div className="glass-panel overflow-hidden">
        <table className="w-full text-left text-xs text-slate-300">
          <thead className="bg-slate-900/80 text-slate-400 border-b border-slate-800 uppercase tracking-wider text-[10px] font-semibold">
            <tr>
              <th className="py-3 px-4">Req ID</th>
              <th className="py-3 px-4">Architecture Component</th>
              <th className="py-3 px-4">AUTOSAR ARXML Entity</th>
              <th className="py-3 px-4">Source Function Symbol</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4">Gap / Evidence Analysis</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {filtered.map((item, idx) => (
              <tr key={idx} className="hover:bg-slate-900/40 transition">
                <td className="py-3.5 px-4 font-mono font-bold text-sky-400 whitespace-nowrap">
                  {item.requirement_id}
                </td>
                <td className="py-3.5 px-4 font-semibold text-slate-200">
                  {item.architecture_component || 'N/A'}
                </td>
                <td className="py-3.5 px-4 font-mono text-[11px] text-purple-300">
                  {item.arxml_entity || 'N/A'}
                </td>
                <td className="py-3.5 px-4 font-mono text-[11px] text-emerald-300">
                  {item.function_symbol ? `${item.source_file}::${item.function_symbol}` : 'N/A'}
                </td>
                <td className="py-3.5 px-4 whitespace-nowrap">
                  {getStatusBadge(item.status)}
                </td>
                <td className="py-3.5 px-4 text-slate-400 text-[11px] max-w-xs">
                  {item.gap_reason ? (
                    <span className="text-amber-300">{item.gap_reason}</span>
                  ) : (
                    <span className="text-emerald-400">Fully verified in codebase.</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
