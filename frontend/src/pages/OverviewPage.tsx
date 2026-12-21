import React from 'react';
import { motion } from 'framer-motion';
import {
  Activity,
  AlertOctagon,
  CheckCircle2,
  Cpu,
  Play,
  ShieldCheck,
  Zap,
  ArrowUpRight,
} from 'lucide-react';
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { DomainSummary } from '../types';

interface Props {
  overview: any;
  domains: DomainSummary[];
  onRunDemo: (domainKey: string, scenarioKey: string) => Promise<void>;
  onSelectIncident: (id: number) => void;
  onSelectDomainForMonitor?: (key: string) => void;
  busy: boolean;
}

const SEV_COLORS: Record<string, string> = {
  critical: '#f43f5e',
  high: '#f59e0b',
  medium: '#06b6d4',
  low: '#10b981',
};

export const OverviewPage: React.FC<Props> = ({
  overview,
  domains,
  onRunDemo,
  onSelectIncident,
  onSelectDomainForMonitor,
  busy,
}) => {
  const kpis = overview?.kpis || {};
  const sevData = (overview?.severity_distribution || []).filter((s: any) => s.value > 0);
  const recent = overview?.recent_incidents || [];

  const cards = [
    { label: 'Monitored Signals', value: kpis.total_monitored_signals ?? 0, icon: Activity, color: 'text-cyan-400', ring: 'border-cyan-500/20' },
    { label: 'Active Incidents', value: kpis.active_incidents ?? 0, icon: AlertOctagon, color: 'text-rose-400', ring: 'border-rose-500/20' },
    { label: 'Critical Anomalies', value: kpis.critical_anomalies ?? 0, icon: Zap, color: 'text-amber-400', ring: 'border-amber-500/20' },
    { label: 'Resolved Investigations', value: kpis.resolved_investigations ?? 0, icon: CheckCircle2, color: 'text-emerald-400', ring: 'border-emerald-500/20' },
    { label: 'Avg Confidence', value: `${Math.round((kpis.average_confidence ?? 0) * 100)}%`, icon: ShieldCheck, color: 'text-indigo-400', ring: 'border-indigo-500/20' },
    { label: 'Mean Investigation', value: `${Math.round(kpis.mean_time_to_investigate_ms ?? 0)} ms`, icon: Cpu, color: 'text-sky-300', ring: 'border-sky-500/20' },
  ];

  return (
    <div className="space-y-6">
      {/* One-Click Enterprise Demo Launchers */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="glass-card rounded-2xl p-6 border border-cyan-500/25 relative overflow-hidden"
      >
        <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
          <div>
            <h2 className="text-base font-bold text-white tracking-tight">Enterprise Multi-Agent Demo Scenarios</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Trigger synthetic telemetry, statistical anomaly detection, and all 13 parallel LangGraph agents end-to-end.
            </p>
          </div>
          <span className="px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-[11px] font-semibold text-emerald-300">
            Level 1 Read-Only Enforced
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
          {[
            {
              key: 'banking',
              scenario: 'payment_gateway_timeout',
              tag: 'DEMO 1 • BANKING',
              title: 'Payment Gateway Timeout',
              sub: 'Latency surge, HTTP 504s & queue buildup',
              accent: 'border-cyan-500/30 hover:border-cyan-400/60',
              tagColor: 'text-cyan-300',
              iconColor: 'text-cyan-400',
            },
            {
              key: 'manufacturing',
              scenario: 'spindle_overheating_wear',
              tag: 'DEMO 2 • MANUFACTURING',
              title: 'Spindle Overheating & Wear',
              sub: 'Thermal spike, RMS vibration & output drop',
              accent: 'border-amber-500/30 hover:border-amber-400/60',
              tagColor: 'text-amber-300',
              iconColor: 'text-amber-400',
            },
            {
              key: 'it_operations',
              scenario: 'api_latency_db_bottleneck',
              tag: 'DEMO 3 • IT OPERATIONS',
              title: 'API Latency & DB Saturation',
              sub: 'Pool exhaustion, slow queries & cascade',
              accent: 'border-indigo-500/30 hover:border-indigo-400/60',
              tagColor: 'text-indigo-300',
              iconColor: 'text-indigo-400',
            },
          ].map((d) => (
            <button
              key={d.key}
              disabled={busy}
              onClick={() => onRunDemo(d.key, d.scenario)}
              className={`group flex items-center justify-between p-4 rounded-xl bg-navy-900/90 hover:bg-navy-800/90 border ${d.accent} text-left transition-all disabled:opacity-50`}
            >
              <div className="min-w-0 pr-2">
                <div className={`text-[10px] font-bold tracking-wider ${d.tagColor}`}>{d.tag}</div>
                <div className="text-xs font-bold text-white mt-0.5 truncate">{d.title}</div>
                <div className="text-[11px] text-slate-400 mt-0.5 truncate">{d.sub}</div>
              </div>
              <div className="w-8 h-8 rounded-lg bg-navy-800 group-hover:bg-navy-700 flex items-center justify-center shrink-0 transition">
                <Play className={`w-4 h-4 ${d.iconColor}`} />
              </div>
            </button>
          ))}
        </div>
      </motion.div>

      {/* KPI Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
        {cards.map((c, idx) => {
          const Icon = c.icon;
          return (
            <motion.div
              key={c.label}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.04 }}
              className={`glass-card glass-card-hover rounded-xl p-4 border ${c.ring}`}
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-[11px] font-medium text-slate-400">{c.label}</span>
                <Icon className={`w-4 h-4 ${c.color}`} />
              </div>
              <div className="text-xl font-extrabold tracking-tight text-white">{c.value}</div>
            </motion.div>
          );
        })}
      </div>

      {/* Severity Donut + Recent Investigations */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="glass-card rounded-2xl p-5 flex flex-col">
          <h3 className="text-sm font-bold text-white mb-2">Incident Severity Breakdown</h3>
          <div className="h-52 flex-1">
            {sevData.length === 0 ? (
              <div className="h-full flex items-center justify-center text-xs text-slate-500">
                Run a demo to populate severity telemetry.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={sevData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={48}
                    outerRadius={76}
                    paddingAngle={4}
                  >
                    {sevData.map((entry: any) => (
                      <Cell key={entry.name} fill={SEV_COLORS[entry.name] || '#38bdf8'} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
          <div className="flex flex-wrap justify-center gap-3 pt-2 border-t border-navy-800/80">
            {['critical', 'high', 'medium', 'low'].map((s) => (
              <div key={s} className="flex items-center gap-1.5 text-[11px] text-slate-300 capitalize">
                <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: SEV_COLORS[s] }} />
                <span>{s}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-2 glass-card rounded-2xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-white">Recent Investigations</h3>
            <span className="text-[11px] text-slate-400">Click any row to inspect</span>
          </div>
          {recent.length === 0 ? (
            <div className="text-xs text-slate-400 py-12 text-center">
              No investigations yet. Launch one of the 3 demo scenarios above to watch the 13 agents in action.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-left text-slate-400 border-b border-navy-700/80">
                    <th className="pb-2.5 font-semibold">ID</th>
                    <th className="pb-2.5 font-semibold">Domain</th>
                    <th className="pb-2.5 font-semibold">Incident</th>
                    <th className="pb-2.5 font-semibold">Probable Root Cause</th>
                    <th className="pb-2.5 font-semibold">Confidence</th>
                    <th className="pb-2.5 font-semibold">Severity</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-navy-800/70">
                  {recent.map((inc: any) => (
                    <tr
                      key={inc.id}
                      onClick={() => onSelectIncident(inc.id)}
                      className="hover:bg-navy-800/60 cursor-pointer transition-colors"
                    >
                      <td className="py-2.5 font-mono text-cyan-400 font-semibold">{inc.incident_code}</td>
                      <td className="py-2.5 text-slate-300">{inc.domain_key}</td>
                      <td className="py-2.5 text-white font-medium">{inc.title}</td>
                      <td className="py-2.5 text-slate-300 max-w-xs truncate">{inc.probable_root_cause}</td>
                      <td className="py-2.5 text-emerald-300 font-bold">
                        {Math.round((inc.confidence_score || 0) * 100)}%
                      </td>
                      <td className="py-2.5">
                        <span
                          className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase"
                          style={{
                            backgroundColor: `${SEV_COLORS[inc.severity] || '#38bdf8'}22`,
                            color: SEV_COLORS[inc.severity] || '#38bdf8',
                          }}
                        >
                          {inc.severity}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* 13 Domain Health Matrix */}
      <div className="glass-card rounded-2xl p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-bold text-white">13-Domain Operational Health Matrix</h3>
          <span className="text-[11px] text-slate-400">3 Primary + 10 Extensible Secondary Domains</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {domains.map((d) => (
            <button
              key={d.key}
              onClick={() => onSelectDomainForMonitor?.(d.key)}
              className="text-left p-3.5 rounded-xl bg-navy-900/90 hover:bg-navy-800/80 border border-navy-700/80 hover:border-cyan-500/35 transition group"
            >
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-xs font-semibold text-white truncate pr-2">{d.name}</span>
                <div className="flex items-center gap-1.5 shrink-0">
                  <span
                    className={`w-2 h-2 rounded-full ${
                      d.status === 'critical'
                        ? 'bg-rose-500 animate-pulse'
                        : d.status === 'degraded'
                        ? 'bg-amber-400'
                        : 'bg-emerald-400'
                    }`}
                  />
                  <ArrowUpRight className="w-3.5 h-3.5 text-slate-500 group-hover:text-cyan-400 transition" />
                </div>
              </div>
              <div className="flex items-center justify-between text-[11px] text-slate-400">
                <span className={`uppercase font-semibold ${d.tier === 'primary' ? 'text-cyan-400' : 'text-slate-400'}`}>
                  {d.tier}
                </span>
                <span>{d.metrics_count} metrics • {d.active_incidents} open</span>
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
