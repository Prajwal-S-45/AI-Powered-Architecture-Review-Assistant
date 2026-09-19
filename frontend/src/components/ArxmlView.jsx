import React from 'react';
import { Cpu, Play, Radio, Clock, Code } from 'lucide-react';

export default function ArxmlView({ arxmlComponents, rawXml }) {
  if (!arxmlComponents || arxmlComponents.length === 0) {
    return <div className="p-8 text-center text-slate-400">No AUTOSAR ARXML components found.</div>;
  }

  return (
    <div className="space-y-6">
      {/* Component Overview Header */}
      <div className="glass-panel p-5 border-purple-500/30 bg-purple-950/10 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Cpu className="w-4 h-4 text-purple-400" />
            <span>AUTOSAR Software Component Hierarchy</span>
          </h3>
          <p className="text-xs text-slate-400">Extracted Application SWCs, Runnables, Ports & Timing Triggers</p>
        </div>
        <span className="px-3 py-1 rounded bg-purple-500/20 text-purple-300 text-xs font-mono font-semibold border border-purple-500/30">
          AUTOSAR R4.0 Schema
        </span>
      </div>

      {/* SWC Tree Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {arxmlComponents.map((comp, idx) => (
          <div key={idx} className="glass-panel p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div>
                <h4 className="text-xs font-bold text-white font-mono">{comp.short_name}</h4>
                <p className="text-[11px] text-slate-400">{comp.component_type}</p>
              </div>
              <span className="text-[10px] text-sky-400 bg-sky-500/10 px-2 py-0.5 rounded font-mono border border-sky-500/20">
                SWC Type
              </span>
            </div>

            {/* Runnables List */}
            <div>
              <h5 className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <Play className="w-3.5 h-3.5 text-emerald-400" /> Runnable Entities
              </h5>
              <div className="space-y-2">
                {comp.runnables.map((r, rIdx) => (
                  <div key={rIdx} className="p-3 rounded-lg bg-slate-900/60 border border-slate-800 text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-200 font-mono">{r.name}</span>
                      <span className="text-[10px] text-purple-300 bg-purple-500/15 px-1.5 py-0.5 rounded">
                        Interval: {r.min_interval * 1000}ms
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-400 font-mono">
                      C Symbol: <strong className="text-emerald-300">{r.symbol}</strong>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Ports List */}
            <div>
              <h5 className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <Radio className="w-3.5 h-3.5 text-sky-400" /> P-Ports & R-Ports
              </h5>
              <div className="grid grid-cols-2 gap-2 text-xs">
                {comp.ports.map((p, pIdx) => (
                  <div key={pIdx} className="p-2.5 rounded bg-slate-900/40 border border-slate-800">
                    <div className="font-mono text-sky-300 text-[11px]">{p.name}</div>
                    <div className="text-[10px] text-slate-400">{p.type} ({p.interface})</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
