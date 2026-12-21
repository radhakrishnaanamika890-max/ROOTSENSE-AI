import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Bot, CheckCircle2, FileDown, HelpCircle, ShieldAlert, Sparkles, XCircle } from 'lucide-react';
import { api } from '../services/api';
import { InvestigationDetail } from '../types';

interface Props {
  investigation: InvestigationDetail | null;
}

export const InvestigationCenterPage: React.FC<Props> = ({ investigation }) => {
  const [beginnerMode, setBeginnerMode] = useState(false);
  const [whatIfMetric, setWhatIfMetric] = useState('');
  const [whatIfResult, setWhatIfResult] = useState<any>(null);
  const [loadingWhatIf, setLoadingWhatIf] = useState(false);

  if (!investigation) {
    return (
      <div className="glass-card rounded-2xl p-12 text-center text-sm text-slate-400">
        Select an incident from Overview / Incident History, or launch a Demo Scenario to inspect the 13-agent investigation.
      </div>
    );
  }

  const { incident, session, agent_executions, hypotheses, evidence } = investigation;
  const metricOptions = Array.from(
    new Set(evidence.filter((e) => e.source_type === 'metric').map((e) => String(e.provenance?.metric || '')))
  ).filter(Boolean);

  const runWhatIf = async () => {
    const target = whatIfMetric || metricOptions[0];
    if (!target) return;
    setLoadingWhatIf(true);
    try {
      const res = await api.whatIf(incident.id, target);
      setWhatIfResult(res);
    } finally {
      setLoadingWhatIf(false);
    }
  };

  const breakdownEntries = Object.entries(session.confidence_breakdown || {});

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">
      {/* Header Banner */}
      <div className="glass-card rounded-2xl p-6 border border-cyan-500/25">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2 text-xs text-cyan-400 font-mono mb-1">
              <span className="px-2 py-0.5 rounded bg-cyan-500/15 border border-cyan-500/30">{incident.incident_code}</span>
              <span>•</span>
              <span>{investigation.domain_name}</span>
              <span>•</span>
              <span>Priority: {incident.priority_score ?? 0}</span>
              <span>•</span>
              <span>FP: {incident.fingerprint}</span>
            </div>
            <h2 className="text-xl font-extrabold tracking-tight text-white">{incident.title}</h2>
            <p className="text-xs text-slate-300 mt-1">
              Probable Root Cause: <span className="text-cyan-300 font-bold">{incident.probable_root_cause}</span>
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setBeginnerMode(!beginnerMode)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold border flex items-center gap-1.5 transition ${
                beginnerMode ? 'bg-indigo-600 text-white border-indigo-500' : 'bg-navy-900 text-slate-300 border-navy-700 hover:border-indigo-500/50'
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              {beginnerMode ? 'Beginner Mode ON' : 'AI Explanation Mode'}
            </button>
            <button
              onClick={() => api.downloadReport(incident.id, 'pdf', incident.incident_code)}
              className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold flex items-center gap-1.5 transition"
            >
              <FileDown className="w-3.5 h-3.5" /> PDF Report
            </button>
            <button
              onClick={() => api.downloadReport(incident.id, 'json', incident.incident_code)}
              className="px-3 py-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-200 text-xs font-semibold border border-navy-700 transition"
            >
              JSON
            </button>
          </div>
        </div>

        <div className="mt-4 p-4 rounded-xl bg-navy-900/90 border border-navy-700 text-xs text-slate-200 leading-relaxed">
          {beginnerMode ? session.beginner_explanation : session.executive_summary}
        </div>

        <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mt-4 text-xs">
          <div className="p-3 rounded-xl bg-navy-900 border border-emerald-500/20">
            <div className="text-slate-400">Heuristic Confidence</div>
            <div className="text-lg font-extrabold text-emerald-400">{Math.round(session.confidence_score * 100)}%</div>
          </div>
          <div className="p-3 rounded-xl bg-navy-900 border border-amber-500/20">
            <div className="text-slate-400">Uncertainty Level</div>
            <div className="text-lg font-extrabold text-amber-300 uppercase">{session.uncertainty_level}</div>
          </div>
          <div className="p-3 rounded-xl bg-navy-900 border border-cyan-500/20">
            <div className="text-slate-400">Data Reliability</div>
            <div className="text-lg font-extrabold text-cyan-300">{Math.round(incident.data_reliability_score * 100)}%</div>
          </div>
          <div className="p-3 rounded-xl bg-navy-900 border border-indigo-500/20">
            <div className="text-slate-400">Completeness</div>
            <div className="text-lg font-extrabold text-indigo-300">{Math.round(session.completeness_score * 100)}%</div>
          </div>
          <div className="p-3 rounded-xl bg-navy-900 border border-rose-500/20">
            <div className="text-slate-400">Blast Radius</div>
            <div className="text-lg font-extrabold text-rose-400">{session.blast_radius?.blast_radius_pct ?? 0}%</div>
          </div>
        </div>
      </div>

      {/* Top 5 Ranked Root Causes + 13 Agents Trace */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-bold text-white mb-3">Ranked Root Cause Hypotheses (Top 5)</h3>
          <div className="space-y-3">
            {hypotheses.map((h) => (
              <div key={h.id} className="p-3.5 rounded-xl bg-navy-900 border border-navy-700 text-xs">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="font-bold text-white">#{h.rank} {h.cause_name}</span>
                  <span className="px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 font-mono font-bold">
                    {Math.round(h.score * 100)}%
                  </span>
                </div>
                <div className="w-full h-1.5 rounded-full bg-navy-800 overflow-hidden mb-2">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-indigo-500"
                    style={{ width: `${Math.round(h.score * 100)}%` }}
                  />
                </div>
                <p className="text-slate-400 mb-2">{h.ranking_rationale}</p>
                <div className="text-[11px] text-emerald-300">
                  Supporting: {h.supporting_evidence.join('; ') || 'None'}
                </div>
                {h.contradicting_evidence.length > 0 && (
                  <div className="text-[11px] text-rose-300 mt-1">
                    Contradicting: {h.contradicting_evidence.join('; ')}
                  </div>
                )}
                {h.missing_evidence.length > 0 && (
                  <div className="text-[11px] text-amber-300 mt-1">
                    Missing: {h.missing_evidence.join('; ')}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-bold text-white mb-3 flex items-center gap-2">
            <Bot className="w-4 h-4 text-cyan-400" />
            13-Agent LangGraph Execution Trace ({session.total_duration_ms} ms)
          </h3>
          <div className="space-y-2 max-h-[480px] overflow-y-auto pr-1">
            {agent_executions.map((ag) => (
              <div key={ag.id} className="p-3 rounded-xl bg-navy-900 border border-navy-800 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-cyan-300 flex items-center gap-1.5">
                    {ag.status === 'failed' ? (
                      <XCircle className="w-3.5 h-3.5 text-rose-400" />
                    ) : (
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                    )}
                    {ag.agent_order}. {ag.agent_name}
                  </span>
                  <span className="text-[10px] text-slate-400 font-mono">{ag.duration_ms} ms</span>
                </div>
                <div className="text-[11px] text-slate-300 mt-1">{ag.output_summary}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Confidence Calibration Breakdown + What-If Counterfactual */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-5 space-y-4">
          <h3 className="text-sm font-bold text-white">Confidence Calibration Breakdown</h3>
          <div className="space-y-2.5 text-xs">
            {breakdownEntries.map(([k, v]) => {
              const isPenalty = k.includes('penalty');
              const pct = Math.min(100, Math.round(Number(v) * 100));
              return (
                <div key={k}>
                  <div className="flex justify-between mb-1">
                    <span className="text-slate-300 capitalize">{k.replace(/_/g, ' ')}</span>
                    <span className={`font-mono ${isPenalty ? 'text-rose-400' : 'text-cyan-300'}`}>{pct}%</span>
                  </div>
                  <div className="w-full h-1.5 rounded-full bg-navy-800 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${isPenalty ? 'bg-rose-500' : 'bg-emerald-500'}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5 space-y-4">
          <div>
            <h3 className="text-sm font-bold text-white mb-2 flex items-center gap-2">
              <HelpCircle className="w-4 h-4 text-indigo-400" />
              What-If Counterfactual Analysis
            </h3>
            <div className="flex gap-2 mb-3">
              <select
                value={whatIfMetric || metricOptions[0] || ''}
                onChange={(e) => setWhatIfMetric(e.target.value)}
                className="flex-1 px-3 py-1.5 rounded-lg bg-navy-900 border border-navy-700 text-xs text-white"
              >
                {metricOptions.map((m) => (
                  <option key={m} value={m}>
                    If {m} had remained normal
                  </option>
                ))}
              </select>
              <button
                onClick={runWhatIf}
                disabled={loadingWhatIf || metricOptions.length === 0}
                className="px-4 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold disabled:opacity-50"
              >
                {loadingWhatIf ? 'Simulating...' : 'Run What-If'}
              </button>
            </div>
            {whatIfResult && (
              <div className="p-3 rounded-xl bg-navy-900 border border-indigo-500/30 text-xs space-y-1">
                <div className="text-amber-300 font-semibold">{whatIfResult.disclaimer}</div>
                <div>Original #1: {whatIfResult.original_top_cause} ({whatIfResult.original_score})</div>
                <div>Counterfactual #1: {whatIfResult.counterfactual_top_cause} ({whatIfResult.counterfactual_score})</div>
              </div>
            )}
          </div>

          <div>
            <h4 className="text-xs font-bold text-slate-200 mb-1.5 flex items-center gap-1.5">
              <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
              Recommended Human Review Next Steps (Read-Only)
            </h4>
            <ul className="list-disc list-inside text-xs text-slate-300 space-y-1">
              {session.next_steps.map((s, i) => (
                <li key={i}>{s}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>

      {/* 10-Question Diagnostic Matrix */}
      {session.ten_questions && Object.keys(session.ten_questions).length > 0 && (
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-bold text-white">10-Question Evidence-Driven Diagnostic Matrix</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            {Object.entries(session.ten_questions).map(([k, v]) => (
              <div key={k} className="p-3.5 rounded-xl bg-navy-900 border border-navy-800">
                <div className="font-semibold text-cyan-300 capitalize mb-1">{k.replace(/_/g, ' ')}</div>
                <div className="text-slate-300 leading-relaxed">{v}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </motion.div>
  );
};
