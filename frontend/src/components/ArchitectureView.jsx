import React, { useState } from 'react';
import { Network, ShieldAlert, Zap, ArrowRight, Lock, Unlock } from 'lucide-react';

export default function ArchitectureView({ topology }) {
  const [selectedNode, setSelectedNode] = useState(null);

  if (!topology) return <div className="p-8 text-center text-slate-400">No architecture topology loaded.</div>;

  const { system_name, ecus, connections } = topology;

  return (
    <div className="space-y-6">
      {/* Topology Header */}
      <div className="glass-panel p-5 flex items-center justify-between border-sky-500/20">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Network className="w-4 h-4 text-sky-400" />
            <span>{system_name}</span>
          </h3>
          <p className="text-xs text-slate-400">Interactive ECU Topology & CAN/FlexRay Communication Graph</p>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="flex items-center gap-1 text-slate-300">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-400" /> Trusted Safety Zone
          </span>
          <span className="flex items-center gap-1 text-slate-300">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-400" /> DMZ Gateway
          </span>
          <span className="flex items-center gap-1 text-slate-300">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-400" /> Untrusted External
          </span>
        </div>
      </div>

      {/* Visual ECU Graph Canvas */}
      <div className="glass-panel p-8 min-h-[380px] relative overflow-hidden bg-slate-950/60 border-slate-800">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 relative z-10">
          {ecus.map((ecu) => {
            const isSelected = selectedNode?.id === ecu.id;
            return (
              <div
                key={ecu.id}
                onClick={() => setSelectedNode(ecu)}
                className={`glass-panel p-5 cursor-pointer transition-all duration-300 border ${
                  isSelected ? 'border-sky-400 ring-2 ring-sky-500/20 bg-slate-900/90' : 'border-slate-800 hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between mb-3">
                  <span className={`w-3 h-3 rounded-full ${
                    ecu.trust_zone.includes('Trusted') ? 'bg-emerald-400 shadow-lg shadow-emerald-500/40' :
                    ecu.trust_zone.includes('DMZ') ? 'bg-amber-400 shadow-lg shadow-amber-500/40' : 'bg-rose-400 shadow-lg shadow-rose-500/40'
                  }`} />
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                    {ecu.criticality}
                  </span>
                </div>
                <h4 className="text-xs font-bold text-white mb-1">{ecu.name}</h4>
                <p className="text-[11px] text-slate-400 mb-3">{ecu.type}</p>
                <div className="text-[10px] font-mono text-sky-300 bg-sky-500/10 px-2 py-1 rounded border border-sky-500/20">
                  HW: {ecu.hardware || 'TriCore'}
                </div>
              </div>
            );
          })}
        </div>

        {/* Connection Link Cards */}
        <div className="mt-8 pt-6 border-t border-slate-800/80">
          <h4 className="text-xs font-bold text-slate-300 mb-3 uppercase tracking-wider">Inter-ECU Communication Paths & Security Status</h4>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {connections.map((conn, idx) => (
              <div key={idx} className="p-3.5 rounded-lg bg-slate-900/60 border border-slate-800 flex items-center justify-between text-xs">
                <div className="space-y-1">
                  <div className="flex items-center gap-1.5 font-semibold text-slate-200">
                    <span>{conn.from_node}</span>
                    <ArrowRight className="w-3 h-3 text-slate-500" />
                    <span>{conn.to_node}</span>
                  </div>
                  <div className="text-[10px] text-slate-400 font-mono">
                    Protocol: {conn.protocol} | Max Latency: {conn.max_latency_ms}ms
                  </div>
                </div>
                <div>
                  {conn.is_encrypted ? (
                    <span className="flex items-center gap-1 text-[10px] text-emerald-400 font-semibold bg-emerald-500/10 px-2 py-1 rounded border border-emerald-500/20">
                      <Lock className="w-3 h-3" /> Encrypted
                    </span>
                  ) : (
                    <span className="flex items-center gap-1 text-[10px] text-rose-400 font-semibold bg-rose-500/10 px-2 py-1 rounded border border-rose-500/20 animate-pulse">
                      <Unlock className="w-3 h-3" /> Unencrypted
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
