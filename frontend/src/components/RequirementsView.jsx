import React, { useState } from 'react';
import { Search, Filter, Shield, Clock, Cpu, CheckCircle } from 'lucide-react';

export default function RequirementsView({ requirements }) {
  const [filterCategory, setFilterCategory] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  if (!requirements) return <div className="p-8 text-center text-slate-400">No requirements parsed yet.</div>;

  const categories = ['ALL', ...new Set(requirements.map(r => r.category))];

  const filteredRequirements = requirements.filter(r => {
    const matchesCat = filterCategory === 'ALL' || r.category === filterCategory;
    const matchesSearch = r.title.toLowerCase().includes(searchQuery.toLowerCase()) || 
                          r.id.toLowerCase().includes(searchQuery.toLowerCase()) ||
                          r.description.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCat && matchesSearch;
  });

  return (
    <div className="space-y-6">
      {/* Top Filter Bar */}
      <div className="glass-panel p-4 flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2 w-full md:w-auto">
          <Search className="w-4 h-4 text-slate-400 ml-2" />
          <input
            type="text"
            placeholder="Search requirements by ID or keyword..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="glass-input px-3 py-1.5 text-xs w-full md:w-80"
          />
        </div>

        {/* Category Filters */}
        <div className="flex items-center gap-1 overflow-x-auto w-full md:w-auto">
          <Filter className="w-3.5 h-3.5 text-slate-400 mr-1" />
          {categories.map(cat => (
            <button
              key={cat}
              onClick={() => setFilterCategory(cat)}
              className={`px-3 py-1 rounded-lg text-xs font-medium transition ${
                filterCategory === cat
                  ? 'bg-sky-500/20 text-sky-300 border border-sky-500/40 font-semibold'
                  : 'text-slate-400 hover:bg-slate-800/40'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Requirements Table Grid */}
      <div className="glass-panel overflow-hidden">
        <table className="w-full text-left text-xs text-slate-300">
          <thead className="bg-slate-900/80 text-slate-400 border-b border-slate-800 uppercase tracking-wider text-[10px] font-semibold">
            <tr>
              <th className="py-3 px-4">Req ID</th>
              <th className="py-3 px-4">Title & Description</th>
              <th className="py-3 px-4">Category</th>
              <th className="py-3 px-4">Priority</th>
              <th className="py-3 px-4">Extracted Constraints</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {filteredRequirements.map(req => (
              <tr key={req.id} className="hover:bg-slate-900/40 transition">
                <td className="py-3.5 px-4 font-mono font-bold text-sky-400 whitespace-nowrap">{req.id}</td>
                <td className="py-3.5 px-4 space-y-1">
                  <div className="font-semibold text-white">{req.title}</div>
                  <div className="text-slate-400 text-[11px] leading-relaxed">{req.description}</div>
                </td>
                <td className="py-3.5 px-4 whitespace-nowrap">
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-[10px] font-mono border border-slate-700">
                    {req.category}
                  </span>
                </td>
                <td className="py-3.5 px-4 whitespace-nowrap">
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                    req.priority === 'High' ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' : 'bg-amber-500/20 text-amber-300'
                  }`}>
                    {req.priority}
                  </span>
                </td>
                <td className="py-3.5 px-4">
                  <div className="flex flex-wrap gap-1">
                    {Object.entries(req.constraints || {}).map(([key, val]) => (
                      <span key={key} className="px-2 py-0.5 rounded bg-purple-500/15 text-purple-300 border border-purple-500/30 text-[10px] font-mono">
                        {key}: {String(val)}
                      </span>
                    ))}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
