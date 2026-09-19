import React from 'react';
import { 
  ShieldAlert, 
  CheckCircle2, 
  AlertTriangle, 
  Cpu, 
  HardDrive, 
  FileText, 
  GitMerge, 
  ArrowUpRight,
  TrendingUp,
  Activity
} from 'lucide-react';
import { PieChart, Pie, Cell, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from 'recharts';

export default function DashboardView({ data, setActiveTab }) {
  if (!data) return <div className="p-8 text-center text-slate-400">Loading analysis data...</div>;

  const { health_score, requirements, findings, traceability_matrix, arxml_components, code_files } = data;

  const criticalFindings = findings.filter(f => f.severity === 'Critical');
  const highFindings = findings.filter(f => f.severity === 'High');
  const mediumFindings = findings.filter(f => f.severity === 'Medium');

  const implementedReqs = traceability_matrix.filter(m => m.status === 'IMPLEMENTED').length;
  const partialReqs = traceability_matrix.filter(m => m.status === 'PARTIALLY_IMPLEMENTED').length;
  const coveragePercent = Math.round(((implementedReqs + partialReqs * 0.5) / (requirements.length || 1)) * 100);

  const severityPieData = [
    { name: 'Critical', value: criticalFindings.length, color: '#f43f5e' },
    { name: 'High', value: highFindings.length, color: '#fbbf24' },
    { name: 'Medium', value: mediumFindings.length, color: '#38bdf8' },
    { name: 'Low/Info', value: findings.length - criticalFindings.length - highFindings.length - mediumFindings.length, color: '#34d399' }
  ].filter(d => d.value > 0);

  const categoryData = [
    { category: 'CPU Risk', count: findings.filter(f => f.category === 'CPU').length },
    { category: 'RAM/Memory', count: findings.filter(f => f.category === 'RAM').length },
    { category: 'Security', count: findings.filter(f => f.category === 'Security').length },
    { category: 'Performance', count: findings.filter(f => f.category === 'Performance').length },
    { category: 'Scalability', count: findings.filter(f => f.category === 'Scalability').length },
  ];

  return (
    <div className="space-y-6">
      {/* Top Banner & Health Score */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {/* System Health Score Card */}
        <div className="glass-panel p-5 relative overflow-hidden flex flex-col justify-between border-sky-500/20">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">Architecture Health Index</span>
            <Activity className="w-4 h-4 text-sky-400 animate-pulse" />
          </div>
          <div className="my-3 flex items-baseline gap-2">
            <span className="text-4xl font-extrabold text-white tracking-tight">{health_score}</span>
            <span className="text-sm text-slate-400">/ 100</span>
          </div>
          <div className="w-full bg-slate-800/80 rounded-full h-2 overflow-hidden">
            <div 
              className={`h-full rounded-full transition-all duration-1000 ${
                health_score >= 80 ? 'bg-emerald-400' : health_score >= 50 ? 'bg-amber-400' : 'bg-rose-500'
              }`}
              style={{ width: `${health_score}%` }}
            />
          </div>
        </div>

        {/* Requirements Coverage Card */}
        <div className="glass-panel p-5 flex flex-col justify-between border-purple-500/20">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">Requirement Traceability</span>
            <FileText className="w-4 h-4 text-purple-400" />
          </div>
          <div className="my-3 flex items-baseline gap-2">
            <span className="text-4xl font-extrabold text-white tracking-tight">{coveragePercent}%</span>
            <span className="text-xs text-emerald-400 font-medium">{implementedReqs} / {requirements.length} Verified</span>
          </div>
          <p className="text-[11px] text-slate-400">Mapped to AUTOSAR Runnables & Source Code</p>
        </div>

        {/* Critical Risk Card */}
        <div className="glass-panel p-5 flex flex-col justify-between border-rose-500/20">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">Critical Vulnerabilities</span>
            <ShieldAlert className="w-4 h-4 text-rose-400" />
          </div>
          <div className="my-3 flex items-baseline gap-2">
            <span className="text-4xl font-extrabold text-rose-400 tracking-tight">{criticalFindings.length}</span>
            <span className="text-xs text-amber-400 font-medium">+{highFindings.length} High Severity</span>
          </div>
          <p className="text-[11px] text-slate-400">Requires Immediate Refactoring</p>
        </div>

        {/* CPU/RAM Optimization Card */}
        <div className="glass-panel p-5 flex flex-col justify-between border-emerald-500/20">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">CPU & RAM Optimization</span>
            <Cpu className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="my-3 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-emerald-300">O(N²) Loop</span>
          </div>
          <p className="text-[11px] text-slate-400">Refactoring Available in Code Optimizer</p>
        </div>
      </div>

      {/* Middle Row: Charts & Category Breakdown */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Severity Distribution */}
        <div className="glass-panel p-5 flex flex-col justify-between">
          <h3 className="text-sm font-bold text-slate-200 mb-4 flex items-center justify-between">
            <span>Finding Severity Distribution</span>
            <span className="text-xs font-normal text-slate-400">{findings.length} Total</span>
          </h3>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={severityPieData} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={50} outerRadius={75} paddingAngle={4}>
                  {severityPieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#090d16', borderColor: '#334155', borderRadius: '8px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-800 text-xs">
            {severityPieData.map((item) => (
              <div key={item.name} className="flex items-center justify-between">
                <span className="flex items-center gap-1.5 text-slate-400">
                  <span className="w-2 h-2 rounded-full" style={{ backgroundColor: item.color }} />
                  {item.name}
                </span>
                <span className="font-semibold text-slate-200">{item.value}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Findings by Domain Category */}
        <div className="glass-panel p-5 md:col-span-2">
          <h3 className="text-sm font-bold text-slate-200 mb-4 flex items-center justify-between">
            <span>Findings by Domain Category</span>
            <button onClick={() => setActiveTab('security')} className="text-xs text-sky-400 hover:underline flex items-center gap-1">
              View All <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={categoryData}>
                <XAxis dataKey="category" stroke="#64748b" fontSize={11} />
                <YAxis stroke="#64748b" fontSize={11} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: '#090d16', borderColor: '#334155', borderRadius: '8px' }} />
                <Bar dataKey="count" fill="#38bdf8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bottom Row: Key Engineering Findings List */}
      <div className="glass-panel p-5">
        <div className="flex items-center justify-between mb-4 border-b border-slate-800 pb-3">
          <div>
            <h3 className="text-sm font-bold text-slate-100">Key Engineering Findings & Evidence</h3>
            <p className="text-xs text-slate-400">Detected across AUTOSAR ARXML, Topology, and C Source Code</p>
          </div>
          <button onClick={() => setActiveTab('code')} className="px-3 py-1.5 rounded-lg bg-sky-500/10 text-sky-300 text-xs font-semibold border border-sky-500/30 hover:bg-sky-500/20 transition">
            Open Code Optimizer
          </button>
        </div>

        <div className="space-y-3">
          {findings.slice(0, 4).map((f) => (
            <div key={f.id} className="p-3.5 rounded-lg bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition flex items-start justify-between">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                    f.severity === 'Critical' ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' :
                    f.severity === 'High' ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30' : 'bg-sky-500/20 text-sky-300 border border-sky-500/30'
                  }`}>
                    {f.severity}
                  </span>
                  <span className="text-xs font-semibold text-slate-200">{f.title}</span>
                  <span className="text-[11px] text-slate-500 font-mono">[{f.category}]</span>
                </div>
                <p className="text-xs text-slate-400">{f.description}</p>
                <div className="flex items-center gap-4 text-[11px] text-slate-500 pt-1">
                  <span>Component: <strong className="text-slate-300">{f.affected_component}</strong></span>
                  {f.related_requirement && (
                    <span>Requirement: <strong className="text-purple-300">{f.related_requirement}</strong></span>
                  )}
                </div>
              </div>
              <div className="text-right">
                <span className="text-[10px] font-mono text-emerald-400 bg-emerald-500/10 px-2 py-1 rounded border border-emerald-500/20">
                  Confidence {(f.confidence * 100).toFixed(0)}%
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
