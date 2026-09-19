import React from 'react';
import { Cpu, Cloud, Sparkles, RefreshCw, Layers } from 'lucide-react';

export default function Header({ projectName, onReloadSample, loading }) {
  return (
    <header className="h-16 glass-panel rounded-none border-b border-slate-800/80 px-6 flex items-center justify-between sticky top-0 z-40 bg-[#090d16]/80 backdrop-blur-md">
      {/* Active Project Title */}
      <div className="flex items-center gap-3">
        <div className="p-2 rounded-lg bg-sky-500/10 border border-sky-500/20 text-sky-400">
          <Layers className="w-5 h-5" />
        </div>
        <div>
          <h2 className="text-sm font-bold text-white tracking-wide">{projectName || 'Automotive Brake System Project'}</h2>
          <div className="flex items-center gap-2 text-[11px] text-slate-400">
            <span>Domain: <strong className="text-slate-200">AUTOSAR & Embedded Systems</strong></span>
            <span>•</span>
            <span className="text-sky-400 font-mono">ASIL-D Critical</span>
          </div>
        </div>
      </div>

      {/* Badges & Actions */}
      <div className="flex items-center gap-3">
        {/* Amazon Bedrock Indicator */}
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-gradient-to-r from-purple-900/40 via-indigo-900/30 to-sky-900/40 border border-purple-500/30 text-purple-200 text-xs shadow-sm">
          <Cloud className="w-3.5 h-3.5 text-purple-400" />
          <span className="font-semibold text-[11px]">AWS Bedrock RAG Engine</span>
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
        </div>

        {/* Load Sample Dataset Button */}
        <button
          onClick={onReloadSample}
          disabled={loading}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-sky-500/10 hover:bg-sky-500/20 border border-sky-500/30 text-sky-300 text-xs font-semibold transition duration-200"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Reload Sample Data</span>
        </button>
      </div>
    </header>
  );
}
