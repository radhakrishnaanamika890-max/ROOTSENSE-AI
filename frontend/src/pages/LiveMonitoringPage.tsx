import React, { useEffect, useState } from 'react';
import { Play, Pause, Square, RotateCcw, FastForward, AlertTriangle, Search, ShieldAlert } from 'lucide-react';
import { AreaChart, Area, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { api } from '../services/api';
import { DomainSummary } from '../types';

interface Props {
  domains: DomainSummary[];
  selectedDomain: string;
  onSelectDomain: (key: string) => void;
  onRunInvestigation: (domainKey: string, scenarioKey: string, missing: boolean, conflicting: boolean) => Promise<void>;
}

export const LiveMonitoringPage: React.FC<Props> = ({
  domains,
  selectedDomain,
  onSelectDomain,
  onRunInvestigation,
}) => {
  const [data, setData] = useState<any>(null);
  const [scenario, setScenario] = useState<string>('normal');
  const [selectedMetric, setSelectedMetric] = useState<string>('');
  const [speed, setSpeed] = useState<number>(1);
  const [injectMissing, setInjectMissing] = useState(false);
  const [injectConflicting, setInjectConflicting] = useState(false);
  const [busy, setBusy] = useState(false);

  const currentDomain = domains.find((d) => d.key === selectedDomain);

  const load = async () => {
    const res = await api.monitoring(selectedDomain);
    setData(res);
  };

  useEffect(() => {
    setSelectedMetric('');
    load();
  }, [selectedDomain]);

  useEffect(() => {
    const timer = setInterval(async () => {
      if (data?.simulation?.status === 'running') {
        await api.simControl({ domain_key: selectedDomain, action: 'step', ticks: 1 });
        await load();
      }
    }, Math.max(1000, Math.round(3000 / speed)));
    return () => clearInterval(timer);
  }, [selectedDomain, data?.simulation?.status, speed]);

  const handleSim = async (action: string) => {
    setBusy(true);
    try {
      await api.simControl({
        domain_key: selectedDomain,
        action,
        scenario_key: scenario,
        speed_multiplier: speed,
        inject_missing_data: injectMissing,
        inject_conflicting_signals: injectConflicting,
        ticks: 2,
      });
      await load();
    } finally {
      setBusy(false);
    }
  };

  const metricNames: string[] = Array.from(new Set((data?.metrics || []).map((m: any) => m.name)));
  const activeMetric = selectedMetric && metricNames.includes(selectedMetric) ? selectedMetric : metricNames[0];

  const latestByMetric: Record<string, any> = {};
  for (const m of data?.metrics || []) {
    latestByMetric[m.name] = m;
  }

  const chartData = (data?.metrics || [])
    .filter((m: any) => m.name === activeMetric)
    .map((m: any, i: number) => ({
      idx: i + 1,
      value: m.value,
      baseline: m.baseline,
    }));

  return (
    <div className="space-y-6">
      {/* Simulation Controller */}
      <div className="glass-card rounded-2xl p-5">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
          <div>
            <h2 className="text-base font-bold text-white">Live Telemetry & Simulation Controller</h2>
            <p className="text-xs text-slate-400">
              Select any of the 13 domains, inject scenarios or telemetry faults, and stream synthetic data.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={selectedDomain}
              onChange={(e) => {
                onSelectDomain(e.target.value);
                setScenario('normal');
              }}
              className="px-3 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white"
            >
              {domains.map((d) => (
                <option key={d.key} value={d.key}>
                  {d.name} ({d.tier})
                </option>
              ))}
            </select>

            <select
              value={scenario}
              onChange={(e) => setScenario(e.target.value)}
              className="px-3 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white"
            >
              <option value="normal">Normal Operating Conditions</option>
              {(currentDomain?.scenarios || []).map((s) => (
                <option key={s.key} value={s.key}>
                  {s.name} ({s.severity})
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button onClick={() => handleSim('start')} disabled={busy} className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold flex items-center gap-1.5 transition">
            <Play className="w-3.5 h-3.5" /> Start
          </button>
          <button onClick={() => handleSim('pause')} disabled={busy} className="px-3 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold flex items-center gap-1.5 transition">
            <Pause className="w-3.5 h-3.5" /> Pause
          </button>
          <button onClick={() => handleSim('stop')} disabled={busy} className="px-3 py-1.5 rounded-lg bg-slate-700 hover:bg-slate-600 text-white text-xs font-semibold flex items-center gap-1.5 transition">
            <Square className="w-3.5 h-3.5" /> Stop
          </button>
          <button onClick={() => handleSim('reset')} disabled={busy} className="px-3 py-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-200 text-xs font-semibold flex items-center gap-1.5 border border-navy-700 transition">
            <RotateCcw className="w-3.5 h-3.5" /> Reset
          </button>
          <button onClick={() => handleSim('step')} disabled={busy} className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold flex items-center gap-1.5 transition">
            <FastForward className="w-3.5 h-3.5" /> Step Tick
          </button>

          <select
            value={speed}
            onChange={(e) => setSpeed(Number(e.target.value))}
            className="px-2.5 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-slate-200"
          >
            <option value={1}>1x Speed</option>
            <option value={2}>2x Speed</option>
            <option value={4}>4x Speed</option>
          </select>

          <label className="flex items-center gap-1.5 text-xs text-slate-300 ml-2 cursor-pointer">
            <input type="checkbox" checked={injectMissing} onChange={(e) => setInjectMissing(e.target.checked)} />
            Missing Data
          </label>
          <label className="flex items-center gap-1.5 text-xs text-slate-300 ml-2 cursor-pointer">
            <input type="checkbox" checked={injectConflicting} onChange={(e) => setInjectConflicting(e.target.checked)} />
            Conflicting Signals
          </label>

          <button
            onClick={() =>
              onRunInvestigation(
                selectedDomain,
                scenario === 'normal' ? (currentDomain?.scenarios[0]?.key || 'normal') : scenario,
                injectMissing,
                injectConflicting
              )
            }
            disabled={busy}
            className="ml-auto px-4 py-1.5 rounded-lg bg-gradient-to-r from-cyan-500 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-white text-xs font-bold flex items-center gap-1.5 shadow-lg shadow-cyan-500/20 transition"
          >
            <Search className="w-3.5 h-3.5" /> Launch 13-Agent Investigation
          </button>
        </div>

        {data?.data_reliability && (
          <div className="mt-4 pt-3 border-t border-navy-800 flex flex-wrap items-center gap-3 text-xs">
            <span className="px-2.5 py-1 rounded-lg bg-navy-900 border border-cyan-500/30 font-semibold text-cyan-300">
              Data Reliability Score: {Math.round((data.data_reliability.score ?? 1) * 100)}%
            </span>
            {(data.data_reliability.warnings || []).map((w: string, i: number) => (
              <span key={i} className="px-2.5 py-1 rounded-lg bg-amber-500/15 text-amber-300 border border-amber-500/30">
                {w}
              </span>
            ))}
            {(data.data_reliability.silent_failures || []).length > 0 && (
              <span className="px-2.5 py-1 rounded-lg bg-rose-500/15 text-rose-300 border border-rose-500/30 flex items-center gap-1">
                <ShieldAlert className="w-3.5 h-3.5" />
                {data.data_reliability.silent_failures.length} Silent Component(s)
              </span>
            )}
          </div>
        )}
      </div>

      {/* Live Metric Cards */}
      {Object.keys(latestByMetric).length > 0 && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {Object.values(latestByMetric).slice(0, 8).map((m: any) => {
            const delta = m.baseline ? (((m.value - m.baseline) / m.baseline) * 100).toFixed(1) : '0.0';
            return (
              <button
                key={m.name}
                onClick={() => setSelectedMetric(m.name)}
                className={`text-left glass-card rounded-xl p-3.5 border transition ${
                  activeMetric === m.name ? 'border-cyan-400/60 bg-navy-800/80' : 'border-navy-700/60 hover:border-cyan-500/30'
                }`}
              >
                <div className="text-[11px] font-medium text-slate-400 truncate">{m.name}</div>
                <div className="flex items-baseline justify-between mt-1">
                  <span className="text-lg font-extrabold text-white">
                    {m.value} <span className="text-[10px] font-normal text-slate-400">{m.unit}</span>
                  </span>
                  <span className="text-[10px] font-mono text-cyan-300">{Number(delta) > 0 ? `+${delta}%` : `${delta}%`}</span>
                </div>
                <div className="text-[10px] text-slate-500 mt-0.5 truncate">{m.component} • base {m.baseline}</div>
              </button>
            );
          })}
        </div>
      )}

      {/* Streaming AreaChart + Anomalies */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 glass-card rounded-2xl p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-white">
              Live Metric Stream {activeMetric ? `(${activeMetric})` : ''}
            </h3>
            {metricNames.length > 0 && (
              <select
                value={activeMetric}
                onChange={(e) => setSelectedMetric(e.target.value)}
                className="px-2.5 py-1 rounded-lg bg-navy-900 border border-navy-700 text-xs text-cyan-300"
              >
                {metricNames.map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            )}
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="rsCyanGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#06b6d4" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <XAxis dataKey="idx" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }} />
                <Legend />
                <Area type="monotone" dataKey="value" stroke="#06b6d4" strokeWidth={2} fill="url(#rsCyanGrad)" name="Observed" />
                <Line type="monotone" dataKey="baseline" stroke="#6366f1" strokeDasharray="4 4" dot={false} name="Baseline" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-bold text-white mb-3 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-400" />
            Detected Anomalies ({data?.anomalies?.length || 0})
          </h3>
          <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
            {(data?.anomalies || []).slice(0, 10).map((a: any) => (
              <div key={a.id} className="p-2.5 rounded-lg bg-navy-900 border border-navy-700 text-xs">
                <div className="flex justify-between font-semibold text-white">
                  <span className="truncate pr-2">{a.metric_name}</span>
                  <span className="text-rose-400 uppercase text-[10px] font-bold shrink-0">{a.severity}</span>
                </div>
                <div className="text-[11px] text-slate-400 mt-1">{a.explanation}</div>
              </div>
            ))}
            {(data?.anomalies || []).length === 0 && (
              <div className="text-xs text-slate-500 py-10 text-center">No anomalies detected yet. Click Step Tick or Start.</div>
            )}
          </div>
        </div>
      </div>

      {/* Logs & Early Warnings */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-bold text-white mb-3">Recent Domain Logs</h3>
          <div className="space-y-1.5 max-h-56 overflow-y-auto font-mono text-[11px]">
            {(data?.logs || []).slice(0, 12).map((l: any) => (
              <div key={l.id} className="p-2 rounded bg-navy-950 border border-navy-800 flex gap-2">
                <span className={l.level === 'ERROR' || l.level === 'CRITICAL' ? 'text-rose-400' : l.level === 'WARN' ? 'text-amber-400' : 'text-cyan-400'}>
                  [{l.level}]
                </span>
                <span className="text-slate-400">{l.component}:</span>
                <span className="text-slate-200">{l.message}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-bold text-white mb-3">Early Warning Intelligence</h3>
          {(data?.early_warnings || []).length === 0 ? (
            <div className="text-xs text-slate-400 py-8 text-center">No early degradation trends detected.</div>
          ) : (
            <div className="space-y-2">
              {data.early_warnings.map((ew: any, idx: number) => (
                <div key={idx} className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs">
                  <div className="font-semibold text-amber-300">{ew.metric_name} ({ew.predicted_risk.toUpperCase()} RISK)</div>
                  <div className="text-slate-300 mt-1">{ew.explanation}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
