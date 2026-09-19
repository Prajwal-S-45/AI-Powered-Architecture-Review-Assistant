import React, { useState } from 'react';
import { UploadCloud, FileCode, CheckCircle, Sparkles, AlertCircle, ArrowRight } from 'lucide-react';

export default function UploadView({ onUploadCustom, onReloadSample, loading }) {
  const [reqFile, setReqFile] = useState(null);
  const [arxmlFile, setArxmlFile] = useState(null);
  const [codeFile, setCodeFile] = useState(null);

  const handleCustomUpload = (e) => {
    e.preventDefault();
    onUploadCustom(reqFile, arxmlFile, codeFile);
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header Banner */}
      <div className="glass-panel p-6 border-sky-500/30 bg-gradient-to-r from-sky-950/30 via-slate-900/60 to-purple-950/30 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-white mb-1">Artifact Upload & Sample Project Center</h2>
          <p className="text-xs text-slate-400">
            Upload custom PDF/MD requirements, AUTOSAR ARXML files, and C/Python code, or load our pre-configured Automotive Brake System dataset.
          </p>
        </div>
        <button
          onClick={onReloadSample}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-sky-500 to-indigo-600 hover:from-sky-400 hover:to-indigo-500 text-white text-xs font-bold shadow-lg shadow-sky-500/25 transition"
        >
          <Sparkles className="w-4 h-4 text-sky-200" />
          <span>Load Automotive Sample Dataset</span>
        </button>
      </div>

      {/* Upload Form */}
      <form onSubmit={handleCustomUpload} className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Requirements Box */}
        <div className="glass-panel p-5 space-y-4 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-2 text-sky-400">
              <FileCode className="w-5 h-5" />
              <h3 className="text-sm font-bold text-slate-200">1. Requirements File</h3>
            </div>
            <p className="text-xs text-slate-400 mb-4">Accepts Markdown (.md), PDF (.pdf), or Text (.txt) specifying latency & security rules.</p>
          </div>
          <div className="border-2 border-dashed border-slate-700/80 rounded-xl p-4 text-center hover:border-sky-500/50 transition bg-slate-950/30">
            <UploadCloud className="w-8 h-8 mx-auto text-slate-500 mb-2" />
            <input
              type="file"
              onChange={(e) => setReqFile(e.target.files[0])}
              className="text-xs text-slate-400 file:mr-2 file:py-1 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-sky-500/10 file:text-sky-300"
            />
            {reqFile && <span className="text-[11px] text-emerald-400 block mt-2">Selected: {reqFile.name}</span>}
          </div>
        </div>

        {/* ARXML Box */}
        <div className="glass-panel p-5 space-y-4 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-2 text-purple-400">
              <FileCode className="w-5 h-5" />
              <h3 className="text-sm font-bold text-slate-200">2. AUTOSAR ARXML</h3>
            </div>
            <p className="text-xs text-slate-400 mb-4">Accepts AUTOSAR R4.0+ XML files (.arxml) containing software component definitions & runnables.</p>
          </div>
          <div className="border-2 border-dashed border-slate-700/80 rounded-xl p-4 text-center hover:border-purple-500/50 transition bg-slate-950/30">
            <UploadCloud className="w-8 h-8 mx-auto text-slate-500 mb-2" />
            <input
              type="file"
              onChange={(e) => setArxmlFile(e.target.files[0])}
              className="text-xs text-slate-400 file:mr-2 file:py-1 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-purple-500/10 file:text-purple-300"
            />
            {arxmlFile && <span className="text-[11px] text-emerald-400 block mt-2">Selected: {arxmlFile.name}</span>}
          </div>
        </div>

        {/* Source Code Box */}
        <div className="glass-panel p-5 space-y-4 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-2 text-emerald-400">
              <FileCode className="w-5 h-5" />
              <h3 className="text-sm font-bold text-slate-200">3. Source Code</h3>
            </div>
            <p className="text-xs text-slate-400 mb-4">Accepts C (.c), C++ (.cpp), or Python (.py) source files for CPU/RAM static analysis.</p>
          </div>
          <div className="border-2 border-dashed border-slate-700/80 rounded-xl p-4 text-center hover:border-emerald-500/50 transition bg-slate-950/30">
            <UploadCloud className="w-8 h-8 mx-auto text-slate-500 mb-2" />
            <input
              type="file"
              onChange={(e) => setCodeFile(e.target.files[0])}
              className="text-xs text-slate-400 file:mr-2 file:py-1 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-emerald-500/10 file:text-emerald-300"
            />
            {codeFile && <span className="text-[11px] text-emerald-400 block mt-2">Selected: {codeFile.name}</span>}
          </div>
        </div>

        {/* Submit Custom Upload */}
        <div className="md:col-span-3 text-right">
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2.5 rounded-xl bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold text-xs shadow-lg shadow-sky-500/20 transition flex items-center gap-2 ml-auto"
          >
            <span>Run Complete Architecture Analysis</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </form>
    </div>
  );
}
