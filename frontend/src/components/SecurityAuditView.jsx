import React from 'react';
import { ShieldAlert, Lock, AlertTriangle, Key, Network, ShieldCheck } from 'lucide-react';

export default function SecurityAuditView({ findings }) {
  if (!findings) return <div className="p-8 text-center text-slate-400">Loading security findings...</div>;

  const securityFindings = findings.filter(f => f.category === 'Security' || f.category === 'Scalability');

  return (
    <div className="space-y-6">
      {/* Security Banner */}
      <div className="glass-panel p-5 border-rose-500/30 bg-rose-950/10 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-rose-400" />
            <span>Security & Scalability Audit Engine</span>
          </h3>
          <p className="text-xs text-slate-400">Automated ISO 26262 ASIL-D & OWASP Embedded Security Verification</p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span className="px-3 py-1 rounded bg-rose-500/20 text-rose-300 font-bold border border-rose-500/30">
            {securityFindings.length} Vulnerabilities Found
          </span>
        </div>
      </div>

      {/* Vulnerability Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {securityFindings.map((f) => (
          <div key={f.id} className="glass-panel p-5 space-y-3 border-slate-800 hover:border-slate-700 transition">
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono text-slate-400">Finding ID: {f.id}</span>
              <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                f.severity === 'Critical' ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' : 'bg-amber-500/20 text-amber-300'
              }`}>
                {f.severity} Severity
              </span>
            </div>

            <h4 className="text-sm font-bold text-white">{f.title}</h4>
            <p className="text-xs text-slate-300 leading-relaxed">{f.description}</p>

            <div className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 space-y-1 font-mono text-[11px]">
              <div className="text-slate-400">Affected Node: <span className="text-sky-300">{f.affected_component}</span></div>
              <div className="text-amber-300">Evidence: {f.evidence}</div>
            </div>

            <div className="pt-2 text-xs text-emerald-400 flex items-start gap-1.5">
              <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
              <div>
                <strong>Recommended Mitigation:</strong>
                <p className="text-slate-300 text-[11px] mt-0.5">{f.recommendation}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
