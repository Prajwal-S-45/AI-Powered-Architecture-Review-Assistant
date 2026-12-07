import React from 'react';
import { Cpu, Play, Radio, Clock, Layers } from 'lucide-react';

export default function ArxmlView({ arxmlComponents }) {
  if (!arxmlComponents || arxmlComponents.length === 0) {
    return <div className="glass-panel p-8 text-center text-slate-400 text-xs">No AUTOSAR ARXML components found. Upload a valid .arxml file to inspect SWCs, ports, interfaces, runnables, and timing events.</div>;
  }

  return (
    <div className="space-y-6">
      <div className="glass-panel p-5 border-purple-500/30 bg-purple-950/10 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Cpu className="w-4 h-4 text-purple-400" />
            <span>AUTOSAR Software Component Hierarchy</span>
          </h3>
          <p className="text-xs text-slate-400">Parsed Application SWCs, Runnables, Ports, Interfaces & Timing Events</p>
        </div>
        <span className="px-3 py-1 rounded bg-purple-500/20 text-purple-300 text-xs font-mono font-semibold border border-purple-500/30">
          {arxmlComponents.length} SWC(s) Parsed
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {arxmlComponents.map((comp, idx) => (
          <div key={idx} className="glass-panel p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div>
                <h4 className="text-xs font-bold text-white font-mono">{comp.short_name}</h4>
                <p className="text-[11px] text-slate-400">{comp.component_type}</p>
              </div>
              <span className="text-[10px] text-sky-400 bg-sky-500/10 px-2 py-0.5 rounded font-mono border border-sky-500/20">
                SWC
              </span>
            </div>

            {/* Runnables */}
            <div>
              <h5 className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <Play className="w-3.5 h-3.5 text-emerald-400" /> Runnable Entities ({comp.runnables?.length || 0})
              </h5>
              <div className="space-y-2">
                {(comp.runnables || []).map((r, rIdx) => (
                  <div key={rIdx} className="p-3 rounded-lg bg-slate-900/60 border border-slate-800 text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-200 font-mono">{r.name}</span>
                      <span className="text-[10px] text-purple-300 bg-purple-500/15 px-1.5 py-0.5 rounded">
                        Interval: {r.min_interval * 1000}ms · {r.can_be_concurrent ? 'Concurrent' : 'Sequential'}
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-400 font-mono">
                      Symbol: <strong className="text-emerald-300">{r.symbol}</strong>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Ports */}
            <div>
              <h5 className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <Radio className="w-3.5 h-3.5 text-sky-400" /> P-Ports & R-Ports ({comp.ports?.length || 0})
              </h5>
              <div className="grid grid-cols-2 gap-2 text-xs">
                {(comp.ports || []).map((p, pIdx) => (
                  <div key={pIdx} className="p-2.5 rounded bg-slate-900/40 border border-slate-800">
                    <div className="font-mono text-sky-300 text-[11px]">{p.name}</div>
                    <div className="text-[10px] text-slate-400">{p.type} ({p.interface})</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Events */}
            {comp.events && comp.events.length > 0 && (
              <div>
                <h5 className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                  <Clock className="w-3.5 h-3.5 text-amber-400" /> Timing & Trigger Events
                </h5>
                <div className="space-y-1.5">
                  {comp.events.map((ev, eIdx) => (
                    <div key={eIdx} className="p-2.5 rounded bg-slate-900/40 border border-slate-800 flex items-center justify-between text-[11px] font-mono">
                      <span className="text-amber-300">{ev.name}</span>
                      <span className="text-slate-400">{ev.trigger} ({ev.period})</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Interfaces */}
            {comp.interfaces && comp.interfaces.length > 0 && (
              <div>
                <h5 className="text-[11px] font-bold text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                  <Layers className="w-3.5 h-3.5 text-purple-400" /> Interfaces
                </h5>
                <div className="flex flex-wrap gap-2">
                  {comp.interfaces.map((iface, iIdx) => (
                    <span key={iIdx} className="px-2.5 py-1 rounded bg-purple-500/10 border border-purple-500/30 text-[10px] font-mono text-purple-300">
                      {iface.name}: [{(iface.elements || []).join(', ')}]
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
