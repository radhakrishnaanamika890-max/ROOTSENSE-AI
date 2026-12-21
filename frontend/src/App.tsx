import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Bell, Lock, Menu, Moon, Search, ShieldCheck, Sun, X } from 'lucide-react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { LoginPage } from './components/LoginPage';
import { PageId, SIDEBAR_ITEMS, Sidebar } from './components/Sidebar';
import { OverviewPage } from './pages/OverviewPage';
import { LiveMonitoringPage } from './pages/LiveMonitoringPage';
import { InvestigationCenterPage } from './pages/InvestigationCenterPage';
import { ProfilePage } from './pages/ProfilePage';
import {
  AIChatPage,
  CausalTimelinePage,
  CrossDomainPage,
  DataSourcesPage,
  DomainExplorerPage,
  EarlyWarningsPage,
  FeedbackPage,
  GraphPage,
  IncidentHistoryPage,
  KnowledgeBasePage,
  MultiAgentActivityPage,
  ReplayPage,
  ReportsAnalyticsPage,
  SettingsPage,
} from './pages/SecondaryPages';
import { api } from './services/api';
import { DomainSummary, IncidentSummary, InvestigationDetail } from './types';
import { getDomainTheme } from './utils/domainThemes';

const MainApp: React.FC = () => {
  const { user, loading, refreshUser } = useAuth();
  const [activePage, setActivePage] = useState<PageId>('overview');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [overview, setOverview] = useState<any>(null);
  const [domains, setDomains] = useState<DomainSummary[]>([]);
  const [incidents, setIncidents] = useState<IncidentSummary[]>([]);
  const [selectedDomain, setSelectedDomain] = useState<string>('banking');
  const [activeInvestigation, setActiveInvestigation] = useState<InvestigationDetail | null>(null);
  const [liveEvents, setLiveEvents] = useState<any[]>([]);
  const [wsConnected, setWsConnected] = useState(false);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [showNotifs, setShowNotifs] = useState(false);
  const [showSearch, setShowSearch] = useState(false);
  const [globalQuery, setGlobalQuery] = useState('');
  const [dataLoading, setDataLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const themeMode: 'dark' | 'light' = user?.preferences?.theme === 'light' ? 'light' : 'dark';
  const favoriteIds: number[] = user?.preferences?.favorite_incidents || [];

  useEffect(() => {
    const root = document.documentElement;
    if (themeMode === 'light') {
      root.classList.add('light');
      root.classList.remove('dark');
    } else {
      root.classList.add('dark');
      root.classList.remove('light');
    }
  }, [themeMode]);

  const refreshAll = async () => {
    setDataLoading(true);
    try {
      const [ov, dom, invs, notifs] = await Promise.all([
        api.overview(),
        api.domains(),
        api.listInvestigations(),
        api.notifications(),
      ]);
      setOverview(ov);
      setDomains(dom.domains);
      setIncidents(invs.incidents);
      setNotifications(notifs.notifications);
      if (!activeInvestigation && invs.incidents.length > 0) {
        const detail = await api.getInvestigation(invs.incidents[0].id);
        setActiveInvestigation(detail);
      }
    } finally {
      setDataLoading(false);
    }
  };

  useEffect(() => {
    if (!user) return;
    refreshAll();

    const wsProto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(`${wsProto}//${window.location.host}/ws/live`);
    ws.onopen = () => setWsConnected(true);
    ws.onclose = () => setWsConnected(false);
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        setLiveEvents((prev) => [msg, ...prev].slice(0, 40));
      } catch {}
    };
    return () => ws.close();
  }, [user?.id]);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 4000);
  };

  const handleToggleTheme = async () => {
    const next = themeMode === 'dark' ? 'light' : 'dark';
    await api.updatePreferences({ theme: next });
    await refreshUser();
  };

  const handleToggleFavorite = async (incidentId: number) => {
    await api.toggleFavorite(incidentId);
    await refreshUser();
  };

  const handleRunInvestigation = async (
    domainKey: string,
    scenarioKey: string,
    injectMissing = false,
    injectConflicting = false
  ) => {
    setBusy(true);
    setSelectedDomain(domainKey);
    try {
      const detail = await api.runInvestigation({
        domain_key: domainKey,
        scenario_key: scenarioKey,
        inject_missing: injectMissing,
        inject_conflicting: injectConflicting,
      });
      setActiveInvestigation(detail);
      await refreshAll();
      setActivePage('investigation-center');
      showToast(`Investigation ${detail.incident.incident_code} completed (${detail.agent_executions.length} agents).`);
    } catch (err: any) {
      showToast(`Error: ${err.message}`);
    } finally {
      setBusy(false);
    }
  };

  const handleSelectIncident = async (id: number) => {
    const detail = await api.getInvestigation(id);
    setActiveInvestigation(detail);
    setSelectedDomain(detail.incident.domain_key);
    setShowSearch(false);
    setActivePage('investigation-center');
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-navy-950 flex items-center justify-center text-cyan-400 text-sm font-medium">
        Initializing ROOTSENSE AI...
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  const activeTheme = getDomainTheme(
    activePage === 'investigation-center' && activeInvestigation
      ? activeInvestigation.incident.domain_key
      : selectedDomain
  );

  const currentLabel =
    activePage === 'profile'
      ? 'User Profile & Preferences'
      : SIDEBAR_ITEMS.find((i) => i.id === activePage)?.label || 'Overview';

  const searchResults = globalQuery.trim()
    ? incidents
        .filter(
          (i) =>
            i.title.toLowerCase().includes(globalQuery.toLowerCase()) ||
            i.incident_code.toLowerCase().includes(globalQuery.toLowerCase()) ||
            i.domain_key.toLowerCase().includes(globalQuery.toLowerCase())
        )
        .slice(0, 6)
    : [];

  return (
    <div
      className="min-h-screen bg-navy-950 text-slate-100 flex relative"
      style={{ backgroundImage: activeTheme.auraStyle }}
    >
      <Sidebar
        activePage={activePage}
        onSelect={setActivePage}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="h-14 border-b border-navy-700/70 bg-navy-900/75 backdrop-blur-xl px-4 sm:px-6 flex items-center justify-between sticky top-0 z-20">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="md:hidden p-1.5 rounded-lg bg-navy-800 text-slate-300 hover:text-white"
            >
              <Menu className="w-4 h-4" />
            </button>
            <span className="text-sm font-bold tracking-tight text-white truncate">{currentLabel}</span>
            <span className={`hidden lg:inline-flex px-2.5 py-0.5 rounded-full border text-[11px] font-semibold ${activeTheme.badgeClass}`}>
              {activeTheme.label}
            </span>
            {activeInvestigation && (
              <span className="hidden sm:inline-flex px-2.5 py-0.5 rounded-full bg-cyan-500/15 border border-cyan-500/30 text-[11px] font-mono text-cyan-300">
                Active: {activeInvestigation.incident.incident_code}
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowSearch(true)}
              className="px-2.5 py-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 border border-navy-700 text-xs text-slate-300 flex items-center gap-1.5 transition"
              title="Global Search"
            >
              <Search className="w-3.5 h-3.5 text-cyan-400" />
              <span className="hidden md:inline">Search</span>
            </button>

            <button
              onClick={handleToggleTheme}
              className="p-2 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300 transition"
              title="Toggle Dark/Light Theme"
            >
              {themeMode === 'dark' ? <Sun className="w-4 h-4 text-amber-300" /> : <Moon className="w-4 h-4 text-indigo-300" />}
            </button>

            <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-navy-800 border border-navy-700 text-[11px] text-slate-300">
              <span className={`w-2 h-2 rounded-full ${wsConnected ? 'bg-emerald-400 animate-pulse' : 'bg-slate-500'}`} />
              <span>{wsConnected ? 'LIVE STREAM' : 'STREAM IDLE'}</span>
            </div>

            <div className="hidden xl:flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-[11px] font-medium text-emerald-300">
              <Lock className="w-3 h-3" />
              <span>Read-Only Enforced</span>
            </div>

            <div className="relative">
              <button
                onClick={() => setShowNotifs(!showNotifs)}
                className="p-2 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300 relative transition"
              >
                <Bell className="w-4 h-4" />
                {notifications.length > 0 && (
                  <span className="absolute top-1 right-1 w-2 h-2 rounded-full bg-cyan-400" />
                )}
              </button>
              {showNotifs && (
                <div className="absolute right-0 mt-2 w-80 glass-card rounded-xl p-3 border border-navy-700 z-30 max-h-80 overflow-y-auto space-y-2">
                  <div className="text-xs font-bold text-white">Notifications</div>
                  {notifications.map((n) => (
                    <div key={n.id} className="p-2 rounded-lg bg-navy-900 border border-navy-800 text-[11px]">
                      <div className="font-semibold text-cyan-300">{n.title}</div>
                      <div className="text-slate-400 mt-0.5">{n.message}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Global Search Modal */}
        {showSearch && (
          <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-start justify-center pt-20 p-4">
            <div className="w-full max-w-lg glass-card rounded-2xl p-4 border border-cyan-500/30 space-y-3">
              <div className="flex items-center gap-2 border-b border-navy-800 pb-2">
                <Search className="w-4 h-4 text-cyan-400" />
                <input
                  autoFocus
                  value={globalQuery}
                  onChange={(e) => setGlobalQuery(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Escape') setShowSearch(false);
                  }}
                  placeholder="Search incidents by ID, title, or domain..."
                  className="flex-1 bg-transparent text-sm text-white focus:outline-none"
                />
                <button onClick={() => setShowSearch(false)} className="text-slate-400 hover:text-white">
                  <X className="w-4 h-4" />
                </button>
              </div>
              <div className="space-y-1.5 max-h-64 overflow-y-auto">
                {searchResults.length === 0 ? (
                  <div className="text-xs text-slate-400 py-4 text-center">
                    {globalQuery ? 'No matching incidents found.' : 'Type to search across your investigations.'}
                  </div>
                ) : (
                  searchResults.map((inc) => (
                    <button
                      key={inc.id}
                      onClick={() => handleSelectIncident(inc.id)}
                      className="w-full text-left p-2.5 rounded-xl bg-navy-900 hover:bg-navy-800 text-xs flex items-center justify-between"
                    >
                      <div>
                        <span className="font-mono text-cyan-400 mr-2">{inc.incident_code}</span>
                        <span className="text-white font-semibold">{inc.title}</span>
                      </div>
                      <span className="text-slate-400">{inc.domain_key}</span>
                    </button>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {/* Main Content */}
        <main className="flex-1 p-4 sm:p-6 overflow-y-auto">
          {toast && (
            <motion.div
              initial={{ opacity: 0, y: -8 }}
              animate={{ opacity: 1, y: 0 }}
              className="mb-4 px-4 py-2.5 rounded-xl bg-cyan-500/15 border border-cyan-500/40 text-xs text-cyan-200 flex items-center gap-2"
            >
              <ShieldCheck className="w-4 h-4 text-cyan-400 shrink-0" />
              <span>{toast}</span>
            </motion.div>
          )}

          {dataLoading && !overview ? (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 animate-pulse">
              {[1, 2, 3].map((k) => (
                <div key={k} className="h-32 rounded-2xl bg-navy-900/70 border border-navy-800" />
              ))}
            </div>
          ) : (
            <AnimatePresence mode="wait">
              <motion.div
                key={activePage}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                transition={{ duration: 0.16 }}
              >
                {activePage === 'overview' && (
                  <OverviewPage
                    overview={overview}
                    domains={domains}
                    onRunDemo={(d, s) => handleRunInvestigation(d, s)}
                    onSelectIncident={handleSelectIncident}
                    onSelectDomainForMonitor={(k) => {
                      setSelectedDomain(k);
                      setActivePage('live-monitoring');
                    }}
                    busy={busy}
                  />
                )}
                {activePage === 'live-monitoring' && (
                  <LiveMonitoringPage
                    domains={domains}
                    selectedDomain={selectedDomain}
                    onSelectDomain={setSelectedDomain}
                    onRunInvestigation={handleRunInvestigation}
                  />
                )}
                {activePage === 'investigation-center' && <InvestigationCenterPage investigation={activeInvestigation} />}
                {activePage === 'multi-agent' && <MultiAgentActivityPage investigation={activeInvestigation} liveEvents={liveEvents} />}
                {activePage === 'domain-explorer' && (
                  <DomainExplorerPage
                    domains={domains}
                    onSelectDomainForMonitor={(k) => {
                      setSelectedDomain(k);
                      setActivePage('live-monitoring');
                    }}
                  />
                )}
                {activePage === 'incident-history' && (
                  <IncidentHistoryPage
                    incidents={incidents}
                    favoriteIds={favoriteIds}
                    onToggleFavorite={handleToggleFavorite}
                    onSelectIncident={handleSelectIncident}
                  />
                )}
                {activePage === 'evidence-graph' && <GraphPage investigation={activeInvestigation} mode="evidence" />}
                {activePage === 'dependency-explorer' && <GraphPage investigation={activeInvestigation} mode="dependency" />}
                {activePage === 'causal-timeline' && <CausalTimelinePage investigation={activeInvestigation} />}
                {activePage === 'early-warnings' && <EarlyWarningsPage domains={domains} />}
                {activePage === 'cross-domain' && <CrossDomainPage />}
                {activePage === 'knowledge-base' && <KnowledgeBasePage domains={domains} />}
                {activePage === 'replay' && <ReplayPage investigation={activeInvestigation} />}
                {activePage === 'ai-chat' && <AIChatPage investigation={activeInvestigation} />}
                {activePage === 'reports' && <ReportsAnalyticsPage incidents={incidents} investigation={activeInvestigation} />}
                {activePage === 'feedback' && <FeedbackPage incidents={incidents} />}
                {activePage === 'data-sources' && <DataSourcesPage domains={domains} />}
                {activePage === 'settings' && <SettingsPage domains={domains} />}
                {activePage === 'profile' && (
                  <ProfilePage
                    incidents={incidents}
                    themeMode={themeMode}
                    onToggleTheme={handleToggleTheme}
                    onSelectIncident={handleSelectIncident}
                  />
                )}
              </motion.div>
            </AnimatePresence>
          )}
        </main>
      </div>
    </div>
  );
};

export default function App() {
  return (
    <AuthProvider>
      <MainApp />
    </AuthProvider>
  );
}
