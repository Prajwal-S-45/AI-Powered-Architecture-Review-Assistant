import React, { useState } from 'react';
import { Bot, Send, Cloud, Sparkles } from 'lucide-react';

export default function AiReviewerView({ onAskAi, selfAuditData, projectName }) {
  const [prompt, setPrompt] = useState('');
  const [messages, setMessages] = useState([
    {
      sender: 'ai',
      text: 'Hello! I am your Amazon Bedrock RAG AI Architecture Review Assistant. Ask me about requirements, security gaps, CPU/RAM optimizations, or traceability in the active project, or switch to Self-Audit to inspect our AWS CDK infrastructure.',
      evidence: [],
    },
  ]);
  const [loading, setLoading] = useState(false);
  const [showSelfAudit, setShowSelfAudit] = useState(false);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!prompt.trim() || loading) return;

    const userText = prompt;
    setPrompt('');
    setMessages((prev) => [...prev, { sender: 'user', text: userText }]);
    setLoading(true);

    try {
      const response = await onAskAi(userText);
      setMessages((prev) => [
        ...prev,
        {
          sender: 'ai',
          text: response.response || 'Response generated from Bedrock RAG Engine.',
          evidence: response.retrieved_evidence || [],
        },
      ]);
    } catch (err) {
      setMessages((prev) => [...prev, { sender: 'ai', text: 'Error connecting to Bedrock service.' }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="glass-panel p-5 border-purple-500/30 flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-purple-500/20 border border-purple-500/30 text-purple-300">
            <Cloud className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <span>Amazon Bedrock RAG AI Reviewer</span>
              <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 text-[10px] font-mono border border-emerald-500/30">
                Active: {projectName || 'Project'}
              </span>
            </h3>
            <p className="text-xs text-slate-400">Context-Grounded Evidence Reasoning Engine</p>
          </div>
        </div>

        <button
          onClick={() => setShowSelfAudit(!showSelfAudit)}
          className="flex items-center gap-2 px-3.5 py-2 rounded-xl bg-gradient-to-r from-purple-600/30 to-indigo-600/30 hover:from-purple-600/50 hover:to-indigo-600/50 border border-purple-500/40 text-purple-200 text-xs font-bold transition shadow-lg"
        >
          <Sparkles className="w-4 h-4 text-purple-300" />
          <span>{showSelfAudit ? 'Switch to Bedrock Chat' : 'Review Platform AWS Architecture (Self-Audit)'}</span>
        </button>
      </div>

      {showSelfAudit ? (
        <div className="space-y-6">
          <div className="glass-panel p-6 border-emerald-500/30 bg-emerald-950/10 flex items-center justify-between">
            <div>
              <span className="text-xs font-semibold text-emerald-400 uppercase tracking-wider">Live CDK & Runtime Inspection</span>
              <h3 className="text-lg font-bold text-white mt-1">
                {selfAuditData?.title || 'AWS Self-Audit'}: {selfAuditData?.overall_health_score || '--'}/100
              </h3>
              <p className="text-xs text-slate-300 mt-1">Evaluated directly from repository CDK stacks and runtime configuration.</p>
            </div>
            <div className="text-right">
              <span className="text-3xl font-extrabold text-emerald-400 font-mono">{selfAuditData?.overall_health_score || '--'}%</span>
              <div className="text-[10px] text-slate-400">AWS Well-Architected Score</div>
            </div>
          </div>

          <div className="glass-panel p-5 space-y-4">
            <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider">Analyzed AWS Infrastructure Components</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {selfAuditData?.aws_services_analyzed?.map((s, idx) => (
                <div key={idx} className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-sky-300 font-mono">{s.component}</span>
                    <span className="text-[10px] text-purple-300 bg-purple-500/20 px-2 py-0.5 rounded border border-purple-500/30">
                      AWS Service
                    </span>
                  </div>
                  <p className="text-slate-400 text-[11px]">{s.role}</p>
                  <div className="pt-2 border-t border-slate-800/80 space-y-1 text-[11px]">
                    <div className="text-emerald-400"><strong>Security:</strong> {s.security_eval}</div>
                    <div className="text-purple-300"><strong>Scalability:</strong> {s.scalability_eval}</div>
                    <div className="text-sky-300"><strong>Performance:</strong> {s.performance_eval}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="glass-panel p-4 space-y-2">
              <h5 className="font-bold text-emerald-400 uppercase text-[11px]">Key Strengths</h5>
              <ul className="space-y-1 text-slate-300 list-disc pl-4">
                {(selfAuditData?.key_strengths || []).map((k, i) => <li key={i}>{k}</li>)}
              </ul>
            </div>
            <div className="glass-panel p-4 space-y-2">
              <h5 className="font-bold text-amber-400 uppercase text-[11px]">Identified Risks</h5>
              <ul className="space-y-1 text-slate-300 list-disc pl-4">
                {(selfAuditData?.identified_risks || []).map((k, i) => <li key={i}>{k}</li>)}
              </ul>
            </div>
            <div className="glass-panel p-4 space-y-2">
              <h5 className="font-bold text-sky-400 uppercase text-[11px]">Optimization Roadmap</h5>
              <ul className="space-y-1 text-slate-300 list-disc pl-4">
                {(selfAuditData?.optimization_roadmap || []).map((k, i) => <li key={i}>{k}</li>)}
              </ul>
            </div>
          </div>
        </div>
      ) : (
        <div className="glass-panel p-5 space-y-4 flex flex-col h-[520px] justify-between">
          <div className="space-y-4 overflow-y-auto pr-2 flex-1">
            {messages.map((m, idx) => (
              <div key={idx} className={`flex gap-3 text-xs leading-relaxed ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                {m.sender === 'ai' && (
                  <div className="w-8 h-8 rounded-lg bg-purple-500/20 border border-purple-500/30 flex items-center justify-center text-purple-300 shrink-0">
                    <Bot className="w-4 h-4" />
                  </div>
                )}
                <div
                  className={`p-4 rounded-2xl max-w-2xl whitespace-pre-wrap space-y-2 ${
                    m.sender === 'user'
                      ? 'bg-sky-500/20 text-sky-100 border border-sky-500/30 rounded-br-none'
                      : 'bg-slate-900/80 text-slate-200 border border-slate-800 rounded-bl-none'
                  }`}
                >
                  <div>{m.text}</div>
                  {m.evidence && m.evidence.length > 0 && (
                    <div className="pt-2 border-t border-slate-700/70 text-[10px] text-slate-400 font-mono">
                      Retrieved RAG Sources: {m.evidence.map((ev) => `${ev.artifact_type}:${ev.source_ref} (${ev.score})`).join(' · ')}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex items-center gap-2 text-xs text-purple-400 animate-pulse">
                <Bot className="w-4 h-4" />
                <span>Retrieving semantic evidence & reasoning...</span>
              </div>
            )}
          </div>

          <form onSubmit={handleSend} className="flex gap-2 pt-3 border-t border-slate-800">
            <input
              type="text"
              placeholder="Ask about requirements, CPU/RAM risks, security gaps, or traceability..."
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              className="glass-input flex-1 px-4 py-2.5 text-xs"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2.5 rounded-xl bg-purple-600 hover:bg-purple-500 text-white font-bold text-xs shadow-lg shadow-purple-600/30 transition flex items-center gap-2"
            >
              <span>Ask Bedrock</span>
              <Send className="w-3.5 h-3.5" />
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
