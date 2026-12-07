import React, { useState } from 'react';
import { Network, ArrowRight, Lock, Unlock, ZoomIn, ZoomOut } from 'lucide-react';

export default function ArchitectureView({ topology }) {
  const [selectedNode, setSelectedNode] = useState(null);
  const [zoom, setZoom] = useState(1);

  if (!topology || (!topology.ecus?.length && !topology.connections?.length)) {
    return <div className="glass-panel p-8 text-center text-slate-400 text-xs">No architecture topology loaded for this project. Upload a JSON, Draw.io, SVG, or arrow-diagram file to visualize components.</div>;
  }

  const { system_name, ecus = [], connections = [] } = topology;

  // Compute deterministic SVG node coordinates across columns
  const cols = Math.max(1, Math.min(4, ecus.length));
  const spacingX = 220;
  const spacingY = 140;
  const positioned = {};
  ecus.forEach((ecu, idx) => {
    const col = idx % cols;
    const row = Math.floor(idx / cols);
    positioned[ecu.id] = {
      ...ecu,
      x: 110 + col * spacingX,
      y: 80 + row * spacingY,
    };
  });
  const svgWidth = Math.max(680, cols * spacingX + 40);
  const svgHeight = Math.max(240, (Math.ceil(ecus.length / cols)) * spacingY + 60);

  return (
    <div className="space-y-6">
      <div className="glass-panel p-5 flex flex-col md:flex-row md:items-center justify-between gap-4 border-sky-500/20">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Network className="w-4 h-4 text-sky-400" />
            <span>{system_name}</span>
          </h3>
          <p className="text-xs text-slate-400">Interactive Component Topology, Trust Zones & Communication Graph</p>
        </div>
        <div className="flex items-center gap-4 text-xs">
          <span className="flex items-center gap-1 text-slate-300"><span className="w-2.5 h-2.5 rounded-full bg-emerald-400" /> Trusted</span>
          <span className="flex items-center gap-1 text-slate-300"><span className="w-2.5 h-2.5 rounded-full bg-amber-400" /> DMZ / Gateway</span>
          <span className="flex items-center gap-1 text-slate-300"><span className="w-2.5 h-2.5 rounded-full bg-rose-400" /> Untrusted</span>
          <div className="flex items-center gap-1 border-l border-slate-700 pl-3">
            <button onClick={() => setZoom((z) => Math.max(0.7, z - 0.15))} className="p-1 rounded bg-slate-800 hover:bg-slate-700"><ZoomOut className="w-3.5 h-3.5" /></button>
            <button onClick={() => setZoom((z) => Math.min(1.5, z + 0.15))} className="p-1 rounded bg-slate-800 hover:bg-slate-700"><ZoomIn className="w-3.5 h-3.5" /></button>
          </div>
        </div>
      </div>

      {/* Interactive SVG Node-Edge Graph */}
      <div className="glass-panel p-4 bg-slate-950/70 border-slate-800 overflow-x-auto">
        <svg
          viewBox={`0 0 ${svgWidth} ${svgHeight}`}
          style={{ transform: `scale(${zoom})`, transformOrigin: 'top left' }}
          className="w-full h-72 transition-transform duration-200"
        >
          <defs>
            <marker id="arrow-safe" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
              <path d="M0,0 L8,4 L0,8 z" fill="#34d399" />
            </marker>
            <marker id="arrow-risk" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
              <path d="M0,0 L8,4 L0,8 z" fill="#fb7185" />
            </marker>
          </defs>

          {connections.map((conn, idx) => {
            const s = positioned[conn.from_node || conn.from];
            const d = positioned[conn.to_node || conn.to];
            if (!s || !d) return null;
            const risk = conn.trust_crossing && !conn.is_encrypted;
            const midX = (s.x + d.x) / 2;
            const midY = (s.y + d.y) / 2 - 12;
            return (
              <g key={idx}>
                <line
                  x1={s.x}
                  y1={s.y}
                  x2={d.x}
                  y2={d.y}
                  stroke={risk ? '#fb7185' : '#34d399'}
                  strokeWidth="2.2"
                  strokeDasharray={risk ? '6 4' : undefined}
                  markerEnd={risk ? 'url(#arrow-risk)' : 'url(#arrow-safe)'}
                />
                <rect x={midX - 42} y={midY - 10} width="84" height="18" rx="4" fill="#0f172a" stroke={risk ? '#fb7185' : '#334155'} />
                <text x={midX} y={midY + 2} textAnchor="middle" fill={risk ? '#fda4af' : '#cbd5e1'} fontSize="9" fontFamily="monospace">
                  {conn.protocol} ({conn.max_latency_ms}ms)
                </text>
              </g>
            );
          })}

          {Object.values(positioned).map((node) => {
            const zone = (node.trust_zone || '').toLowerCase();
            const strokeColor = zone.includes('trusted') && !zone.includes('untrusted')
              ? '#34d399'
              : zone.includes('dmz')
              ? '#fbbf24'
              : '#fb7185';
            const isSel = selectedNode?.id === node.id;
            return (
              <g key={node.id} onClick={() => setSelectedNode(node)} className="cursor-pointer">
                <rect
                  x={node.x - 78}
                  y={node.y - 32}
                  width="156"
                  height="64"
                  rx="10"
                  fill={isSel ? '#1e293b' : '#0b1220'}
                  stroke={isSel ? '#38bdf8' : strokeColor}
                  strokeWidth={isSel ? '2.5' : '1.6'}
                />
                <circle cx={node.x - 62} cy={node.y - 16} r="4" fill={strokeColor} />
                <text x={node.x + 4} y={node.y - 12} textAnchor="middle" fill="#f8fafc" fontSize="10" fontWeight="bold">
                  {node.name.length > 20 ? `${node.name.slice(0, 19)}…` : node.name}
                </text>
                <text x={node.x} y={node.y + 4} textAnchor="middle" fill="#94a3b8" fontSize="9">
                  {node.type}
                </text>
                <text x={node.x} y={node.y + 19} textAnchor="middle" fill="#38bdf8" fontSize="8" fontFamily="monospace">
                  {node.criticality} | {node.hardware || 'Component'}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {selectedNode && (
        <div className="glass-panel p-4 border-sky-500/40 text-xs flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="text-slate-400">Selected Component:</span>{' '}
            <strong className="text-white">{selectedNode.name}</strong> ({selectedNode.type})
          </div>
          <div className="flex gap-4 font-mono text-[11px]">
            <span className="text-amber-300">Zone: {selectedNode.trust_zone}</span>
            <span className="text-purple-300">Criticality: {selectedNode.criticality}</span>
            {selectedNode.hardware && <span className="text-sky-300">HW: {selectedNode.hardware}</span>}
          </div>
        </div>
      )}

      {/* Connection List */}
      <div className="glass-panel p-5">
        <h4 className="text-xs font-bold text-slate-300 mb-3 uppercase tracking-wider">Communication Paths & Trust Boundary Status</h4>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {connections.map((conn, idx) => (
            <div key={idx} className="p-3.5 rounded-lg bg-slate-900/60 border border-slate-800 flex items-center justify-between text-xs">
              <div className="space-y-1">
                <div className="flex items-center gap-1.5 font-semibold text-slate-200">
                  <span>{conn.from_node || conn.from}</span>
                  <ArrowRight className="w-3 h-3 text-slate-500" />
                  <span>{conn.to_node || conn.to}</span>
                </div>
                <div className="text-[10px] text-slate-400 font-mono">
                  Protocol: {conn.protocol} | Max Latency: {conn.max_latency_ms}ms
                </div>
              </div>
              {conn.is_encrypted ? (
                <span className="flex items-center gap-1 text-[10px] text-emerald-400 font-semibold bg-emerald-500/10 px-2 py-1 rounded border border-emerald-500/20">
                  <Lock className="w-3 h-3" /> Encrypted
                </span>
              ) : (
                <span className="flex items-center gap-1 text-[10px] text-rose-400 font-semibold bg-rose-500/10 px-2 py-1 rounded border border-rose-500/20">
                  <Unlock className="w-3 h-3" /> Unencrypted
                </span>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
