export interface DomainTheme {
  key: string;
  label: string;
  accentHex: string;
  badgeClass: string;
  borderClass: string;
  auraStyle: string;
  patternHint: string;
}

export const DOMAIN_THEMES: Record<string, DomainTheme> = {
  it_operations: {
    key: 'it_operations',
    label: 'IT & Software Operations',
    accentHex: '#06b6d4',
    badgeClass: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
    borderClass: 'border-cyan-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(6,182,212,0.12), transparent 40%), radial-gradient(circle at 20% 90%, rgba(99,102,241,0.10), transparent 40%)',
    patternHint: 'Code-grid & network topology',
  },
  banking: {
    key: 'banking',
    label: 'Banking & Finance',
    accentHex: '#10b981',
    badgeClass: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
    borderClass: 'border-emerald-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(16,185,129,0.12), transparent 40%), radial-gradient(circle at 20% 90%, rgba(20,184,166,0.10), transparent 40%)',
    patternHint: 'Financial ledger & transaction stream',
  },
  manufacturing: {
    key: 'manufacturing',
    label: 'Manufacturing',
    accentHex: '#f59e0b',
    badgeClass: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
    borderClass: 'border-amber-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(245,158,11,0.12), transparent 40%), radial-gradient(circle at 20% 90%, rgba(249,115,22,0.10), transparent 40%)',
    patternHint: 'Industrial telemetry & machinery grid',
  },
  healthcare: {
    key: 'healthcare',
    label: 'Healthcare Operations',
    accentHex: '#2dd4bf',
    badgeClass: 'bg-teal-500/15 text-teal-300 border-teal-500/35',
    borderClass: 'border-teal-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(45,212,191,0.12), transparent 40%), radial-gradient(circle at 20% 90%, rgba(56,189,248,0.10), transparent 40%)',
    patternHint: 'Clinical facility infrastructure',
  },
  agriculture: {
    key: 'agriculture',
    label: 'Agriculture',
    accentHex: '#84cc16',
    badgeClass: 'bg-lime-500/15 text-lime-300 border-lime-500/35',
    borderClass: 'border-lime-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(132,204,22,0.12), transparent 40%), radial-gradient(circle at 20% 90%, rgba(34,197,94,0.10), transparent 40%)',
    patternHint: 'Precision soil & irrigation telemetry',
  },
  energy: {
    key: 'energy',
    label: 'Energy & Utilities',
    accentHex: '#eab308',
    badgeClass: 'bg-yellow-500/15 text-yellow-300 border-yellow-500/35',
    borderClass: 'border-yellow-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(234,179,8,0.12), transparent 40%), radial-gradient(circle at 20% 90%, rgba(6,182,212,0.10), transparent 40%)',
    patternHint: 'Grid waveform & substation load',
  },
  logistics: {
    key: 'logistics',
    label: 'Logistics & Supply Chain',
    accentHex: '#8b5cf6',
    badgeClass: 'bg-violet-500/15 text-violet-300 border-violet-500/35',
    borderClass: 'border-violet-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(139,92,246,0.12), transparent 40%), radial-gradient(circle at 20% 90%, rgba(249,115,22,0.08), transparent 40%)',
    patternHint: 'Route & fulfillment network',
  },
  telecom: {
    key: 'telecom',
    label: 'Telecom',
    accentHex: '#38bdf8',
    badgeClass: 'bg-sky-500/15 text-sky-300 border-sky-500/35',
    borderClass: 'border-sky-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(56,189,248,0.12), transparent 40%), radial-gradient(circle at 20% 90%, rgba(168,85,247,0.10), transparent 40%)',
    patternHint: 'RF signal & backhaul wave',
  },
  smart_cities: {
    key: 'smart_cities',
    label: 'Smart Cities',
    accentHex: '#6366f1',
    badgeClass: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/35',
    borderClass: 'border-indigo-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(99,102,241,0.14), transparent 40%), radial-gradient(circle at 20% 90%, rgba(6,182,212,0.10), transparent 40%)',
    patternHint: 'Urban corridor & signal grid',
  },
  water: {
    key: 'water',
    label: 'Water Management',
    accentHex: '#0ea5e9',
    badgeClass: 'bg-sky-500/15 text-sky-300 border-sky-500/35',
    borderClass: 'border-sky-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(14,165,233,0.14), transparent 40%), radial-gradient(circle at 20% 90%, rgba(45,212,191,0.10), transparent 40%)',
    patternHint: 'Hydraulic flow & pressure wave',
  },
  buildings: {
    key: 'buildings',
    label: 'Smart Buildings',
    accentHex: '#64748b',
    badgeClass: 'bg-slate-500/15 text-slate-200 border-slate-500/35',
    borderClass: 'border-slate-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(100,116,139,0.14), transparent 40%), radial-gradient(circle at 20% 90%, rgba(6,182,212,0.08), transparent 40%)',
    patternHint: 'Architectural BMS grid',
  },
  education: {
    key: 'education',
    label: 'Education Systems',
    accentHex: '#a855f7',
    badgeClass: 'bg-purple-500/15 text-purple-300 border-purple-500/35',
    borderClass: 'border-purple-500/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(168,85,247,0.13), transparent 40%), radial-gradient(circle at 20% 90%, rgba(59,130,246,0.10), transparent 40%)',
    patternHint: 'Knowledge network & assessment cluster',
  },
  aviation: {
    key: 'aviation',
    label: 'Aviation Operations',
    accentHex: '#38bdf8',
    badgeClass: 'bg-sky-500/15 text-sky-200 border-sky-400/35',
    borderClass: 'border-sky-400/30',
    auraStyle: 'radial-gradient(circle at 80% 10%, rgba(56,189,248,0.13), transparent 40%), radial-gradient(circle at 20% 90%, rgba(148,163,184,0.10), transparent 40%)',
    patternHint: 'Flight-path & radar telemetry',
  },
};

export function getDomainTheme(domainKey?: string): DomainTheme {
  return DOMAIN_THEMES[domainKey || 'it_operations'] || DOMAIN_THEMES.it_operations;
}
