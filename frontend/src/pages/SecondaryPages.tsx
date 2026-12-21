import React, { useEffect, useState } from 'react';
import {
  Bot,
  Clock,
  Database,
  Download,
  MessageSquare,
  Pause,
  Play,
  RotateCcw,
  Send,
  ShieldCheck,
  ThumbsUp,
} from 'lucide-react';
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { EvidenceAndDependencyGraph } from '../graphs/EvidenceAndDependencyGraph';
import { DomainSummary, IncidentSummary, InvestigationDetail } from '../types';

export const MultiAgentActivityPage: React.FC<{ investigation: InvestigationDetail | null; liveEvents: any[] }> = ({
  investigation,
  liveEvents,
}) => {
  const execs = investigation?.agent_executions || [];
  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl p-5">
        <h2 className="text-base font-bold text-white mb-1">Multi-Agent Activity & Cost Analysis</h2>
        <p className="text-xs text-slate-400">
          Real-time WebSocket stream and structured execution audit for all 13 specialized LangGraph agents.
        </p>
        {liveEvents.length > 0 && (
          <div className="mt-4 p-3 rounded-xl bg-navy-950 border border-cyan-500/20 max-h-40 overflow-y-auto space-y-1 font-mono text-[11px]">
            {liveEvents.slice(0, 10).map((ev, i) => (
              <div key={i} className="text-cyan-300">
                [{ev.type}] {ev.agent_name || ev.domain_key || ''} — {ev.output_summary || ev.message || JSON.stringify(ev)}
              </div>
            ))}
          </div>
        )}
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {execs.map((ag) => (
          <div key={ag.id} className="glass-card rounded-xl p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-bold text-cyan-300 flex items-center gap-1.5">
                <Bot className="w-4 h-4" /> {ag.agent_order}. {ag.agent_name}
              </span>
              <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 uppercase">
                {ag.status}
              </span>
            </div>
            <div className="text-[11px] text-slate-400 mb-2">{ag.task}</div>
            <div className="text-xs text-slate-200">{ag.output_summary}</div>
            <div className="mt-3 pt-2 border-t border-navy-800 flex justify-between text-[10px] text-slate-400 font-mono">
              <span>Duration: {ag.duration_ms} ms</span>
              <span>Tokens: {ag.tokens_used}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const DomainExplorerPage: React.FC<{
  domains: DomainSummary[];
  onSelectDomainForMonitor: (key: string) => void;
}> = ({ domains, onSelectDomainForMonitor }) => {
  const [selected, setSelected] = useState<DomainSummary | null>(domains[0] || null);
  useEffect(() => {
    if (!selected && domains.length > 0) setSelected(domains[0]);
  }, [domains]);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="glass-card rounded-2xl p-4 space-y-2 max-h-[75vh] overflow-y-auto">
        <h2 className="text-sm font-bold text-white mb-2">All 13 Domain Modules</h2>
        {domains.map((d) => (
          <button
            key={d.key}
            onClick={() => setSelected(d)}
            className={`w-full text-left p-3 rounded-xl border transition ${
              selected?.key === d.key
                ? 'bg-cyan-500/15 border-cyan-500/40 text-white'
                : 'bg-navy-900 border-navy-800 text-slate-300 hover:bg-navy-800'
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold">{d.name}</span>
              <span className="text-[10px] uppercase px-2 py-0.5 rounded bg-navy-800 text-cyan-300">{d.tier}</span>
            </div>
            <div className="text-[11px] text-slate-400 mt-1 line-clamp-2">{d.description}</div>
          </button>
        ))}
      </div>

      {selected && (
        <div className="lg:col-span-2 glass-card rounded-2xl p-6 space-y-5">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="text-lg font-bold text-white">{selected.name}</h2>
              <p className="text-xs text-slate-300 mt-1">{selected.overview}</p>
              <div className="mt-2 text-[11px] text-emerald-300">{selected.read_only_notice}</div>
            </div>
            <button
              onClick={() => onSelectDomainForMonitor(selected.key)}
              className="px-3.5 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold shrink-0"
            >
              Open Live Monitor
            </button>
          </div>

          <div>
            <h3 className="text-xs font-bold text-slate-200 uppercase mb-2">Monitored Metrics ({selected.metrics.length})</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
              {selected.metrics.map((m) => (
                <div key={m.name} className="p-3 rounded-lg bg-navy-900 border border-navy-800 text-xs">
                  <div className="font-semibold text-cyan-300">{m.name}</div>
                  <div className="text-[11px] text-slate-400">
                    Component: {m.component} • Baseline: {m.baseline} {m.unit} • Crit: {m.crit_threshold} {m.unit}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h3 className="text-xs font-bold text-slate-200 uppercase mb-2">Predefined Incident Scenarios ({selected.scenarios.length})</h3>
            <div className="space-y-2">
              {selected.scenarios.map((s) => (
                <div key={s.key} className="p-3 rounded-lg bg-navy-900 border border-navy-800 text-xs">
                  <div className="flex justify-between font-semibold text-white">
                    <span>{s.name}</span>
                    <span className="text-amber-300 uppercase text-[10px]">{s.severity}</span>
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1">{s.description}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export const IncidentHistoryPage: React.FC<{
  incidents: IncidentSummary[];
  favoriteIds?: number[];
  onToggleFavorite?: (id: number) => void;
  onSelectIncident: (id: number) => void;
}> = ({ incidents, favoriteIds = [], onToggleFavorite, onSelectIncident }) => {
  const [search, setSearch] = useState('');
  const [domainFilter, setDomainFilter] = useState('all');
  const [severityFilter, setSeverityFilter] = useState('all');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [favOnly, setFavOnly] = useState(false);
  const [historyMem, setHistoryMem] = useState<any[]>([]);
  const [compareLeft, setCompareLeft] = useState<number | ''>('');
  const [compareRight, setCompareRight] = useState<number | ''>('');
  const [cmpResult, setCmpResult] = useState<any>(null);

  useEffect(() => {
    api.history().then((r) => setHistoryMem(r.historical_incidents));
  }, []);

  const uniqueDomains = Array.from(new Set(incidents.map((i) => i.domain_key)));
  const filtered = incidents.filter((i) => {
    if (domainFilter !== 'all' && i.domain_key !== domainFilter) return false;
    if (severityFilter !== 'all' && i.severity !== severityFilter) return false;
    if (favOnly && !favoriteIds.includes(i.id)) return false;
    if (startDate && i.detected_at && i.detected_at.slice(0, 10) < startDate) return false;
    if (endDate && i.detected_at && i.detected_at.slice(0, 10) > endDate) return false;
    return (
      i.title.toLowerCase().includes(search.toLowerCase()) ||
      i.incident_code.toLowerCase().includes(search.toLowerCase()) ||
      i.domain_key.toLowerCase().includes(search.toLowerCase())
    );
  });

  const runCompare = async () => {
    if (!compareLeft || !compareRight) return;
    const res = await api.compareInvestigations(Number(compareLeft), Number(compareRight));
    setCmpResult(res);
  };

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h2 className="text-base font-bold text-white">Investigation History & Global Search</h2>
          <div className="flex flex-wrap items-center gap-2">
            <select value={domainFilter} onChange={(e) => setDomainFilter(e.target.value)} className="px-2.5 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white">
              <option value="all">All Domains</option>
              {uniqueDomains.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
            <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="px-2.5 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white">
              <option value="all">All Severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
            <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="px-2 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white" title="Start Date" />
            <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} className="px-2 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white" title="End Date" />
            <label className="flex items-center gap-1 text-xs text-amber-300 cursor-pointer">
              <input type="checkbox" checked={favOnly} onChange={(e) => setFavOnly(e.target.checked)} />
              Favorites
            </label>
            <input
              type="text"
              placeholder="Search incident ID, domain, or title..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="px-3 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white w-52"
            />
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-slate-400 border-b border-navy-700">
                <th className="pb-2">Fav</th>
                <th className="pb-2">ID</th>
                <th className="pb-2">Domain</th>
                <th className="pb-2">Title</th>
                <th className="pb-2">Root Cause</th>
                <th className="pb-2">Priority</th>
                <th className="pb-2">Confidence</th>
                <th className="pb-2">Tags</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800">
              {filtered.map((inc) => {
                const isFav = favoriteIds.includes(inc.id);
                return (
                  <tr key={inc.id} onClick={() => onSelectIncident(inc.id)} className="hover:bg-navy-800/60 cursor-pointer">
                    <td className="py-2.5 pr-2" onClick={(e) => { e.stopPropagation(); onToggleFavorite?.(inc.id); }}>
                      <span className={`text-sm ${isFav ? 'text-amber-400' : 'text-slate-600 hover:text-amber-300'}`}>★</span>
                    </td>
                    <td className="py-2.5 font-mono text-cyan-400">{inc.incident_code}</td>
                    <td className="py-2.5 text-slate-300">{inc.domain_key}</td>
                    <td className="py-2.5 text-white">{inc.title}</td>
                    <td className="py-2.5 text-slate-300 max-w-xs truncate">{inc.probable_root_cause}</td>
                    <td className="py-2.5 text-amber-300 font-mono">{inc.priority_score ?? 0}</td>
                    <td className="py-2.5 text-emerald-300">{Math.round(inc.confidence_score * 100)}%</td>
                    <td className="py-2.5">
                      <div className="flex flex-wrap gap-1">
                        {(inc.tags || []).slice(0, 2).map((t) => (
                          <span key={t} className="px-1.5 py-0.5 rounded bg-navy-800 text-[10px] text-slate-300">{t}</span>
                        ))}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Side-by-side comparison */}
      <div className="glass-card rounded-2xl p-5">
        <h3 className="text-sm font-bold text-white mb-3">Side-by-Side Investigation Comparison</h3>
        <div className="flex flex-wrap gap-2 mb-4">
          <select value={compareLeft} onChange={(e) => setCompareLeft(Number(e.target.value))} className="px-3 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white">
            <option value="">Select Left Incident</option>
            {incidents.map((i) => <option key={i.id} value={i.id}>{i.incident_code} - {i.title}</option>)}
          </select>
          <select value={compareRight} onChange={(e) => setCompareRight(Number(e.target.value))} className="px-3 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white">
            <option value="">Select Right Incident</option>
            {incidents.map((i) => <option key={i.id} value={i.id}>{i.incident_code} - {i.title}</option>)}
          </select>
          <button onClick={runCompare} className="px-4 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold">
            Compare
          </button>
        </div>
        {cmpResult && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            {[cmpResult.left, cmpResult.right].map((side: any, idx: number) => (
              <div key={idx} className="p-4 rounded-xl bg-navy-900 border border-navy-700 space-y-1">
                <div className="font-bold text-cyan-300">{side.incident.incident_code} — {side.incident.title}</div>
                <div>Domain: {side.domain_name}</div>
                <div>Root Cause: {side.incident.probable_root_cause}</div>
                <div>Confidence: {Math.round((side.session?.confidence_score || 0) * 100)}%</div>
                <div>Blast Radius: {side.session?.blast_radius?.blast_radius_pct ?? 0}%</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Historical Memory */}
      <div className="glass-card rounded-2xl p-5">
        <h3 className="text-sm font-bold text-white mb-3">Historical Incident Memory</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {historyMem.map((h) => (
            <div key={h.id} className="p-3.5 rounded-xl bg-navy-900 border border-navy-800 text-xs">
              <div className="font-mono text-cyan-400">{h.incident_code} ({h.domain_key})</div>
              <div className="font-bold text-white mt-0.5">{h.title}</div>
              <div className="text-slate-300 mt-1">Cause: {h.root_cause}</div>
              <div className="text-[11px] text-slate-400 mt-1">{h.resolution_notes}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export const GraphPage: React.FC<{ investigation: InvestigationDetail | null; mode: 'evidence' | 'dependency' }> = ({
  investigation,
  mode,
}) => {
  if (!investigation) {
    return <div className="glass-card rounded-2xl p-8 text-center text-xs text-slate-400">Select or run an investigation first.</div>;
  }
  const br = investigation.session?.blast_radius;
  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl p-5">
        <h2 className="text-base font-bold text-white mb-1">
          {mode === 'evidence' ? 'Interactive Evidence Graph' : 'Dependency & Blast Radius Explorer'}
        </h2>
        <p className="text-xs text-slate-400 mb-4">
          {investigation.incident.incident_code} — {investigation.incident.title}
        </p>
        <EvidenceAndDependencyGraph investigation={investigation} mode={mode} />
      </div>
      {mode === 'dependency' && br && (
        <div className="glass-card rounded-2xl p-5 grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div>
            <div className="text-slate-400 mb-1">Directly Affected</div>
            <div className="text-amber-300 font-medium">{br.directly_affected?.join(', ') || 'None'}</div>
          </div>
          <div>
            <div className="text-slate-400 mb-1">Indirectly Affected</div>
            <div className="text-indigo-300 font-medium">{br.indirectly_affected?.join(', ') || 'None'}</div>
          </div>
          <div>
            <div className="text-slate-400 mb-1">Operational Impact</div>
            <div className="text-rose-300 font-medium">{br.estimated_operational_impact}</div>
          </div>
        </div>
      )}
    </div>
  );
};

export const CausalTimelinePage: React.FC<{ investigation: InvestigationDetail | null }> = ({ investigation }) => {
  const [stageFilter, setStageFilter] = useState('all');
  const [windowFilter, setWindowFilter] = useState('all');
  if (!investigation) {
    return <div className="glass-card rounded-2xl p-8 text-center text-xs text-slate-400">Select or run an investigation first.</div>;
  }
  const allTl = investigation.session?.timeline || [];
  const timeline = allTl.filter((t, idx) => {
    if (stageFilter !== 'all' && t.stage !== stageFilter) return false;
    if (windowFilter === 'first_half') return idx < Math.ceil(allTl.length / 2);
    if (windowFilter === 'second_half') return idx >= Math.floor(allTl.length / 2);
    return true;
  });
  return (
    <div className="glass-card rounded-2xl p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-bold text-white">Causal Timeline</h2>
          <p className="text-xs text-slate-400">Chronological sequence from first abnormal signal to impact propagation.</p>
        </div>
        <div className="flex gap-2">
          <select value={windowFilter} onChange={(e) => setWindowFilter(e.target.value)} className="px-3 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white">
            <option value="all">Full Time Window</option>
            <option value="first_half">Early Onset Window</option>
            <option value="second_half">Propagation Window</option>
          </select>
          <select value={stageFilter} onChange={(e) => setStageFilter(e.target.value)} className="px-3 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white">
            <option value="all">All Stages</option>
            <option value="anomaly">Anomalies</option>
            <option value="log_error">Log Errors</option>
            <option value="event">Events</option>
          </select>
        </div>
      </div>
      <div className="space-y-3 border-l-2 border-cyan-500/40 pl-4 ml-2">
        {timeline.map((t, i) => (
          <div key={i} className="p-3 rounded-xl bg-navy-900 border border-navy-800 text-xs relative">
            <div className="flex items-center justify-between mb-1">
              <span className="font-bold text-cyan-300 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5" /> {t.title}
              </span>
              <span className="text-[10px] font-mono text-slate-400">{t.timestamp}</span>
            </div>
            <div className="text-slate-300">{t.details}</div>
            <div className="text-[10px] text-slate-500 mt-1">Component: {t.component} • Stage: {t.stage}</div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const EarlyWarningsPage: React.FC<{ domains: DomainSummary[] }> = ({ domains }) => {
  const [domainKey, setDomainKey] = useState('banking');
  const [warnings, setWarnings] = useState<any[]>([]);
  useEffect(() => {
    api.monitoring(domainKey).then((r) => setWarnings(r.early_warnings || []));
  }, [domainKey]);

  return (
    <div className="glass-card rounded-2xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-white">Early Warning Intelligence</h2>
          <p className="text-xs text-slate-400">Detects gradual degradation via moving averages and slope trends before full threshold breach.</p>
        </div>
        <select value={domainKey} onChange={(e) => setDomainKey(e.target.value)} className="px-3 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white">
          {domains.map((d) => <option key={d.key} value={d.key}>{d.name}</option>)}
        </select>
      </div>
      {warnings.length === 0 ? (
        <div className="text-xs text-slate-400 py-6 text-center">No early warnings active for {domainKey}. Run simulation ticks in Live Monitoring.</div>
      ) : (
        <div className="space-y-3">
          {warnings.map((w, i) => (
            <div key={i} className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs">
              <div className="font-bold text-amber-300">{w.metric_name} ({w.component}) — {w.predicted_risk.toUpperCase()}</div>
              <div className="text-slate-200 mt-1">{w.explanation}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export const CrossDomainPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  useEffect(() => {
    api.crossDomain().then(setData);
  }, []);
  return (
    <div className="glass-card rounded-2xl p-5 space-y-4">
      <h2 className="text-base font-bold text-white">Cross-Domain Intelligence</h2>
      <p className="text-xs text-slate-400">
        Identifies overlapping anomalies across Energy, Manufacturing, IT Operations, Banking, Telecom, and Water. Never claims causation from simultaneous timestamps alone.
      </p>
      <div className="text-xs text-cyan-300">Active Domains with Recent Anomalies: {(data?.active_domains || []).join(', ') || 'None'}</div>
      {(data?.correlations || []).length === 0 ? (
        <div className="text-xs text-slate-400 py-6 text-center">Run investigations in multiple domains (e.g., Energy + Manufacturing or IT + Banking) to observe cross-domain correlations.</div>
      ) : (
        <div className="space-y-3">
          {data.correlations.map((c: any, i: number) => (
            <div key={i} className="p-4 rounded-xl bg-navy-900 border border-indigo-500/30 text-xs space-y-1">
              <div className="font-bold text-indigo-300">{c.source_domain} ↔ {c.target_domain} (Strength: {c.correlation_strength})</div>
              <div className="text-slate-200">{c.rationale}</div>
              <div className="text-[11px] text-amber-300">{c.causation_disclaimer}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export const KnowledgeBasePage: React.FC<{ domains: DomainSummary[] }> = ({ domains }) => {
  const [domainKey, setDomainKey] = useState(domains[0]?.key || 'banking');
  const dom = domains.find((d) => d.key === domainKey) || domains[0];
  return (
    <div className="glass-card rounded-2xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-bold text-white">Root Cause Knowledge Base</h2>
        <select value={domainKey} onChange={(e) => setDomainKey(e.target.value)} className="px-3 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white">
          {domains.map((d) => <option key={d.key} value={d.key}>{d.name}</option>)}
        </select>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {(dom?.knowledge_base || []).map((kb) => (
          <div key={kb.pattern_id} className="p-4 rounded-xl bg-navy-900 border border-navy-700 text-xs space-y-1.5">
            <div className="flex justify-between">
              <span className="font-mono text-cyan-400">{kb.pattern_id}</span>
              <span className="text-indigo-300">{kb.category}</span>
            </div>
            <div className="font-bold text-white">{kb.cause_name}</div>
            <div className="text-slate-300">{kb.explanation}</div>
            <div className="text-[11px] text-slate-400">Symptoms: {kb.symptoms.join(', ')}</div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const ReplayPage: React.FC<{ investigation: InvestigationDetail | null }> = ({ investigation }) => {
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speedMs, setSpeedMs] = useState(900);

  const execs = investigation?.agent_executions || [];
  useEffect(() => {
    if (!playing || execs.length === 0) return;
    const timer = setInterval(() => {
      setStep((prev) => {
        if (prev + 1 >= execs.length) {
          setPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, speedMs);
    return () => clearInterval(timer);
  }, [playing, execs.length, speedMs]);

  if (!investigation) {
    return <div className="glass-card rounded-2xl p-8 text-center text-xs text-slate-400">Select an investigation to replay its execution.</div>;
  }

  return (
    <div className="glass-card rounded-2xl p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-white">Investigation Replay — {investigation.incident.incident_code}</h2>
          <p className="text-xs text-slate-400">Step {Math.min(step + 1, execs.length)} of {execs.length}</p>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={() => setPlaying(!playing)} className="px-3 py-1.5 rounded-lg bg-cyan-600 text-white text-xs font-medium flex items-center gap-1">
            {playing ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
            {playing ? 'Pause' : 'Play'}
          </button>
          <button onClick={() => { setPlaying(false); setStep(0); }} className="px-3 py-1.5 rounded-lg bg-navy-800 text-slate-200 text-xs font-medium flex items-center gap-1 border border-navy-700">
            <RotateCcw className="w-3.5 h-3.5" /> Restart
          </button>
          <select value={speedMs} onChange={(e) => setSpeedMs(Number(e.target.value))} className="px-2.5 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white">
            <option value={1200}>0.75x</option>
            <option value={800}>1x</option>
            <option value={350}>2.5x</option>
          </select>
        </div>
      </div>
      <div className="space-y-2">
        {execs.slice(0, step + 1).map((ag) => (
          <div key={ag.id} className="p-3 rounded-xl bg-navy-900 border border-cyan-500/20 text-xs">
            <div className="font-bold text-cyan-300">{ag.agent_order}. {ag.agent_name}</div>
            <div className="text-slate-200 mt-0.5">{ag.output_summary}</div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const AIChatPage: React.FC<{ investigation: InvestigationDetail | null }> = ({ investigation }) => {
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState<{ role: 'user' | 'ai'; text: string; citations?: string[] }[]>([]);
  const [busy, setBusy] = useState(false);

  if (!investigation) {
    return <div className="glass-card rounded-2xl p-8 text-center text-xs text-slate-400">Select an investigation first to ask natural language questions.</div>;
  }

  const ask = async (qText?: string) => {
    const q = (qText ?? question).trim();
    if (!q) return;
    setMessages((m) => [...m, { role: 'user', text: q }]);
    setQuestion('');
    setBusy(true);
    try {
      const res = await api.chat(investigation.incident.id, q);
      setMessages((m) => [...m, { role: 'ai', text: res.answer, citations: res.evidence_citations }]);
    } finally {
      setBusy(false);
    }
  };

  const prompts = [
    'Which component first showed abnormal behavior?',
    'What is the blast radius?',
    'What evidence supports this root cause?',
    'Why is the diagnosis confidence at this level?',
    'Are there similar previous incidents?',
  ];

  return (
    <div className="glass-card rounded-2xl p-5 flex flex-col h-[72vh]">
      <div className="mb-3">
        <h2 className="text-base font-bold text-white flex items-center gap-2">
          <MessageSquare className="w-4 h-4 text-cyan-400" />
          Natural Language Investigation ({investigation.incident.incident_code})
        </h2>
        <div className="flex flex-wrap gap-1.5 mt-2">
          {prompts.map((p) => (
            <button key={p} onClick={() => ask(p)} className="px-2.5 py-1 rounded-full bg-navy-800 hover:bg-navy-700 text-[11px] text-cyan-300 border border-navy-700">
              {p}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto space-y-3 p-3 rounded-xl bg-navy-950 border border-navy-800 mb-3">
        {messages.length === 0 && (
          <div className="text-xs text-slate-500 text-center py-10">Ask any question about this incident. Answers are strictly grounded in persisted evidence.</div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`p-3 rounded-xl text-xs max-w-3xl ${m.role === 'user' ? 'ml-auto bg-indigo-600/30 border border-indigo-500/40 text-white' : 'bg-navy-900 border border-navy-700 text-slate-200 whitespace-pre-line'}`}>
            <div>
              {m.text.split(/(\*\*[^*]+\*\*)/g).map((part, idx) =>
                part.startsWith('**') && part.endsWith('**') ? (
                  <strong key={idx} className="text-cyan-300 font-semibold">{part.slice(2, -2)}</strong>
                ) : (
                  <span key={idx}>{part}</span>
                )
              )}
            </div>
            {m.citations && m.citations.length > 0 && (
              <div className="mt-1.5 text-[10px] text-cyan-400 font-mono">Citations: {m.citations.join(', ')}</div>
            )}
          </div>
        ))}
      </div>

      <div className="flex gap-2">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && ask()}
          placeholder="Ask about root cause, timeline, evidence, or blast radius..."
          className="flex-1 px-3 py-2 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white"
        />
        <button onClick={() => ask()} disabled={busy} className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold flex items-center gap-1.5">
          <Send className="w-3.5 h-3.5" /> Ask
        </button>
      </div>
    </div>
  );
};

export const ReportsAnalyticsPage: React.FC<{
  incidents: IncidentSummary[];
  investigation: InvestigationDetail | null;
}> = ({ incidents, investigation }) => {
  const [analytics, setAnalytics] = useState<any>(null);
  useEffect(() => {
    api.analytics().then(setAnalytics);
  }, [incidents.length]);

  const confData = investigation?.session?.confidence_history || [];
  return (
    <div className="space-y-6">
      {analytics && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="glass-card rounded-2xl p-5">
            <h3 className="text-sm font-bold text-white mb-3">Incidents by Domain (Avg Reliability: {Math.round((analytics.average_data_reliability ?? 1) * 100)}%)</h3>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.domain_comparison || []}>
                  <XAxis dataKey="domain" stroke="#94a3b8" fontSize={10} />
                  <YAxis stroke="#94a3b8" fontSize={10} allowDecimals={false} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', fontSize: 12 }} />
                  <Bar dataKey="incidents" fill="#06b6d4" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="glass-card rounded-2xl p-5">
            <h3 className="text-sm font-bold text-white mb-3">Agent Average Execution Duration (ms)</h3>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.agent_performance || []}>
                  <XAxis dataKey="agent" stroke="#94a3b8" fontSize={9} />
                  <YAxis stroke="#94a3b8" fontSize={10} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', fontSize: 12 }} />
                  <Bar dataKey="avg_duration_ms" fill="#6366f1" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      <div className="glass-card rounded-2xl p-5">
        <h2 className="text-base font-bold text-white mb-3">Report Center (PDF, JSON, CSV)</h2>
        <div className="space-y-2">
          {incidents.map((inc) => (
            <div key={inc.id} className="p-3 rounded-xl bg-navy-900 border border-navy-800 flex flex-wrap items-center justify-between gap-3 text-xs">
              <div>
                <span className="font-mono text-cyan-400 mr-2">{inc.incident_code}</span>
                <span className="font-semibold text-white">{inc.title}</span>
                <span className="text-slate-400 ml-2">({inc.domain_key})</span>
              </div>
              <div className="flex gap-2">
                <button onClick={() => api.downloadReport(inc.id, 'pdf', inc.incident_code)} className="px-3 py-1 rounded bg-cyan-600 hover:bg-cyan-500 text-white flex items-center gap-1">
                  <Download className="w-3 h-3" /> PDF
                </button>
                <button onClick={() => api.downloadReport(inc.id, 'json', inc.incident_code)} className="px-3 py-1 rounded bg-navy-800 hover:bg-navy-700 text-slate-200 border border-navy-700">
                  JSON
                </button>
                <button onClick={() => api.downloadReport(inc.id, 'csv', inc.incident_code)} className="px-3 py-1 rounded bg-navy-800 hover:bg-navy-700 text-slate-200 border border-navy-700">
                  CSV
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
      {confData.length > 0 && (
        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-bold text-white mb-3">Confidence Evolution History</h3>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={confData}>
                <XAxis dataKey="stage" stroke="#94a3b8" fontSize={11} />
                <YAxis domain={[0, 1]} stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', fontSize: 12 }} />
                <Line type="monotone" dataKey="score" stroke="#10b981" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
};

export const FeedbackPage: React.FC<{ incidents: IncidentSummary[] }> = ({ incidents }) => {
  const [incidentId, setIncidentId] = useState<number>(incidents[0]?.id || 0);
  const [verdict, setVerdict] = useState('correct');
  const [corrected, setCorrected] = useState('');
  const [notes, setNotes] = useState('');
  const [list, setList] = useState<any[]>([]);
  const [msg, setMsg] = useState('');

  const load = () => api.listFeedback().then((r) => setList(r.feedback));
  useEffect(() => {
    load();
    if (!incidentId && incidents[0]) setIncidentId(incidents[0].id);
  }, [incidents]);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!incidentId) return;
    await api.submitFeedback({ incident_id: incidentId, verdict, corrected_root_cause: corrected, notes });
    setMsg('Feedback saved to historical ranking memory.');
    setNotes('');
    setCorrected('');
    load();
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <form onSubmit={submit} className="glass-card rounded-2xl p-5 space-y-3 text-xs">
        <h2 className="text-base font-bold text-white flex items-center gap-2">
          <ThumbsUp className="w-4 h-4 text-cyan-400" /> Human Feedback Learning
        </h2>
        <p className="text-slate-400">Record investigator validation without automatically retraining production models.</p>
        {msg && <div className="p-2 rounded bg-emerald-500/15 text-emerald-300">{msg}</div>}
        <select value={incidentId} onChange={(e) => setIncidentId(Number(e.target.value))} className="w-full px-3 py-2 rounded-lg bg-navy-900 border border-navy-700 text-white">
          {incidents.map((i) => <option key={i.id} value={i.id}>{i.incident_code} - {i.title}</option>)}
        </select>
        <select value={verdict} onChange={(e) => setVerdict(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-navy-900 border border-navy-700 text-white">
          <option value="correct">Diagnosis Correct</option>
          <option value="partially_correct">Partially Correct</option>
          <option value="incorrect">Diagnosis Incorrect</option>
        </select>
        <input value={corrected} onChange={(e) => setCorrected(e.target.value)} placeholder="Corrected root cause (optional)" className="w-full px-3 py-2 rounded-lg bg-navy-900 border border-navy-700 text-white" />
        <textarea value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Investigator notes..." rows={3} className="w-full px-3 py-2 rounded-lg bg-navy-900 border border-navy-700 text-white" />
        <button type="submit" className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white font-semibold">Submit Feedback</button>
      </form>

      <div className="glass-card rounded-2xl p-5 space-y-2 text-xs">
        <h3 className="text-sm font-bold text-white mb-2">Submitted Feedback Log</h3>
        {list.map((f) => (
          <div key={f.id} className="p-3 rounded-lg bg-navy-900 border border-navy-800">
            <div className="font-semibold text-cyan-300">Incident #{f.incident_id} — {f.verdict}</div>
            {f.corrected_root_cause && <div className="text-amber-300">Corrected: {f.corrected_root_cause}</div>}
            <div className="text-slate-300 mt-1">{f.notes}</div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const DataSourcesPage: React.FC<{ domains: DomainSummary[] }> = ({ domains }) => {
  const [domainKey, setDomainKey] = useState('banking');
  const [sources, setSources] = useState<any[]>([]);
  useEffect(() => {
    api.monitoring(domainKey).then((r) => setSources(r.data_sources || []));
  }, [domainKey]);

  return (
    <div className="glass-card rounded-2xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-bold text-white flex items-center gap-2">
          <Database className="w-4 h-4 text-cyan-400" /> Data Sources & Trust Scores
        </h2>
        <select value={domainKey} onChange={(e) => setDomainKey(e.target.value)} className="px-3 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white">
          {domains.map((d) => <option key={d.key} value={d.key}>{d.name}</option>)}
        </select>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {sources.map((s) => (
          <div key={s.id} className="p-4 rounded-xl bg-navy-900 border border-navy-800 text-xs">
            <div className="font-bold text-white">{s.name}</div>
            <div className="text-slate-400 uppercase text-[10px] mt-0.5">{s.source_type}</div>
            <div className="mt-2 flex justify-between">
              <span className="text-emerald-300">Trust: {Math.round(s.trust_score * 100)}%</span>
              <span className="text-cyan-300 uppercase">{s.status}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const SettingsPage: React.FC<{ domains?: DomainSummary[] }> = ({ domains = [] }) => {
  const { user } = useAuth();
  const [ai, setAi] = useState<any>(null);
  const [sec, setSec] = useState<any>(null);
  const [health, setHealth] = useState<any>(null);
  const [dbHealth, setDbHealth] = useState<any>(null);
  const [audit, setAudit] = useState<any[]>([]);
  const [thDomain, setThDomain] = useState('banking');
  const [thMetric, setThMetric] = useState('');
  const [warnVal, setWarnVal] = useState('450');
  const [critVal, setCritVal] = useState('900');
  const [thMsg, setThMsg] = useState('');

  useEffect(() => {
    api.aiSettings().then(setAi);
    api.securityStatus().then(setSec);
    api.health().then(setHealth);
    api.dbHealth().then(setDbHealth);
    api.auditLogs().then((r) => setAudit(r.audit_logs));
  }, []);

  const selectedDom = domains.find((d) => d.key === thDomain) || domains[0];

  const changeProvider = async (p: string) => {
    const res = await api.updateAiSettings(p);
    setAi((prev: any) => ({ ...prev, ai_provider: res.ai_provider }));
  };

  const saveThreshold = async (e: React.FormEvent) => {
    e.preventDefault();
    const mName = thMetric || selectedDom?.metrics[0]?.name;
    if (!mName) return;
    await api.updateThresholds(thDomain, {
      metric_name: mName,
      warn_threshold: Number(warnVal),
      crit_threshold: Number(critVal),
    });
    setThMsg(`Updated thresholds for ${thDomain}:${mName}`);
  };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="glass-card rounded-2xl p-5 text-xs space-y-2">
          <h2 className="text-base font-bold text-white">User Profile</h2>
          <div>Username: <span className="text-cyan-300 font-semibold">{user?.username}</span></div>
          <div>Full Name: {user?.full_name}</div>
          <div>Email: {user?.email}</div>
          <div>Role: <span className="px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300">{user?.role}</span></div>
        </div>

        <div className="glass-card rounded-2xl p-5 text-xs space-y-2">
          <h2 className="text-base font-bold text-white">System Health</h2>
          <div>API Status: <span className="text-emerald-300 font-semibold">{health?.status || 'checking'}</span></div>
          <div>Database: <span className="text-emerald-300 font-semibold">{dbHealth?.status || 'checking'} ({dbHealth?.engine})</span></div>
          <div>Version: {health?.version || '1.0.0'}</div>
        </div>

        <div className="glass-card rounded-2xl p-5 text-xs space-y-2">
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-400" /> Read-Only Security Status
          </h2>
          <div className="text-emerald-300 font-semibold">{sec?.challenge_level}</div>
          <div>Read-Only Enforced: {String(sec?.read_only_enforced)}</div>
          <div>Remediation APIs Enabled: {String(sec?.remediation_apis_enabled)}</div>
          <div>Read-Only Tools Registered: {sec?.registered_tools_count}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-5 text-xs space-y-3">
          <h2 className="text-base font-bold text-white">AI Reasoning Provider</h2>
          <p className="text-slate-400">Supports deterministic fallback, local Ollama, Gemini API, or OpenAI API.</p>
          <div className="flex flex-wrap gap-2">
            {(ai?.available_providers || ['deterministic', 'ollama', 'gemini', 'openai']).map((p: string) => (
              <button
                key={p}
                onClick={() => changeProvider(p)}
                className={`px-3 py-1.5 rounded-lg border font-medium uppercase ${
                  ai?.ai_provider === p ? 'bg-cyan-600 border-cyan-500 text-white' : 'bg-navy-900 border-navy-700 text-slate-300'
                }`}
              >
                {p}
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={saveThreshold} className="glass-card rounded-2xl p-5 text-xs space-y-3">
          <h2 className="text-base font-bold text-white">Configurable Anomaly Thresholds</h2>
          {thMsg && <div className="p-2 rounded bg-emerald-500/15 text-emerald-300">{thMsg}</div>}
          <div className="grid grid-cols-2 gap-2">
            <select value={thDomain} onChange={(e) => { setThDomain(e.target.value); setThMetric(''); }} className="px-2.5 py-1.5 rounded bg-navy-900 border border-navy-700 text-white">
              {domains.map((d) => <option key={d.key} value={d.key}>{d.name}</option>)}
            </select>
            <select value={thMetric || selectedDom?.metrics[0]?.name || ''} onChange={(e) => setThMetric(e.target.value)} className="px-2.5 py-1.5 rounded bg-navy-900 border border-navy-700 text-white">
              {(selectedDom?.metrics || []).map((m) => <option key={m.name} value={m.name}>{m.name}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <input type="number" step="0.1" value={warnVal} onChange={(e) => setWarnVal(e.target.value)} placeholder="Warn Threshold" className="px-2.5 py-1.5 rounded bg-navy-900 border border-navy-700 text-white" />
            <input type="number" step="0.1" value={critVal} onChange={(e) => setCritVal(e.target.value)} placeholder="Crit Threshold" className="px-2.5 py-1.5 rounded bg-navy-900 border border-navy-700 text-white" />
          </div>
          <button type="submit" className="px-4 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white font-semibold">Save Thresholds</button>
        </form>
      </div>

      <div className="glass-card rounded-2xl p-5 text-xs">
        <h3 className="text-sm font-bold text-white mb-3">Investigation & Security Audit Trail</h3>
        <div className="max-h-64 overflow-y-auto space-y-1.5 font-mono text-[11px]">
          {audit.map((a) => (
            <div key={a.id} className="p-2 rounded bg-navy-900 border border-navy-800 flex justify-between">
              <span className="text-cyan-300">{a.action} ({a.resource})</span>
              <span className="text-slate-400">{a.username} • {a.timestamp}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
