import React from 'react';
import {
  LayoutDashboard,
  UploadCloud,
  FileText,
  Network,
  Cpu,
  Code,
  GitMerge,
  ShieldAlert,
  Bot,
  FileCheck
} from 'lucide-react';

const menuItems = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'upload', label: 'Projects & Upload', icon: UploadCloud },
  { id: 'requirements', label: 'Requirements', icon: FileText },
  { id: 'architecture', label: 'Architecture Graph', icon: Network },
  { id: 'arxml', label: 'AUTOSAR ARXML', icon: Cpu },
  { id: 'code', label: 'Code & CPU/RAM', icon: Code },
  { id: 'traceability', label: 'Traceability Matrix', icon: GitMerge },
  { id: 'security', label: 'All Findings & Security', icon: ShieldAlert },
  { id: 'ai-reviewer', label: 'Bedrock AI Reviewer', icon: Bot, badge: 'Bedrock' },
  { id: 'report', label: 'Export Report', icon: FileCheck },
];

export default function Sidebar({ activeTab, setActiveTab, findingsCount = 0, projectName }) {
  return (
    <aside className="w-64 glass-panel rounded-none border-r border-slate-800/60 p-4 flex flex-col justify-between h-screen sticky top-0">
      <div>
        <div className="flex items-center gap-3 px-2 py-3 mb-6 border-b border-slate-800/80">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-sky-400 via-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-sky-500/20 animate-neon-pulse">
            <Bot className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="font-bold text-sm text-white tracking-wide leading-tight">ArchReview AI</h1>
            <p className="text-[11px] text-sky-400 font-medium">AUTOSAR & AWS Native</p>
          </div>
        </div>

        <nav className="space-y-1">
          {menuItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-xs font-medium transition-all duration-200 ${
                  isActive
                    ? 'bg-gradient-to-r from-sky-500/20 to-purple-500/10 text-sky-300 border border-sky-500/30 shadow-md shadow-sky-500/10 font-semibold'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <Icon className={`w-4 h-4 ${isActive ? 'text-sky-400' : 'text-slate-400'}`} />
                  <span>{item.label}</span>
                </div>
                {item.id === 'security' && findingsCount > 0 ? (
                  <span className="px-1.5 py-0.5 text-[10px] font-bold rounded bg-rose-500/20 text-rose-300 border border-rose-500/30">
                    {findingsCount}
                  </span>
                ) : item.badge ? (
                  <span className="px-1.5 py-0.5 text-[9px] font-bold tracking-wider uppercase rounded bg-purple-500/20 text-purple-300 border border-purple-500/30">
                    {item.badge}
                  </span>
                ) : null}
              </button>
            );
          })}
        </nav>
      </div>

      <div className="pt-4 border-t border-slate-800/80 px-2">
        <div className="glass-panel p-3 rounded-lg border border-slate-700/40 bg-slate-900/40">
          <div className="flex items-center justify-between text-[11px] text-slate-400 mb-1">
            <span>Active Workspace</span>
            <span className="flex items-center gap-1 text-emerald-400 font-semibold">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping" />
              Ready
            </span>
          </div>
          <p className="text-[10px] text-slate-400 truncate">{projectName || 'No project selected'}</p>
        </div>
      </div>
    </aside>
  );
}
