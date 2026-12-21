import React from 'react';
import { motion } from 'framer-motion';
import {
  LayoutDashboard,
  Activity,
  SearchCheck,
  Bot,
  Layers,
  History,
  Share2,
  GitBranch,
  Clock,
  AlertTriangle,
  Network,
  BookOpen,
  PlayCircle,
  MessageSquare,
  FileBarChart,
  ThumbsUp,
  Database,
  Settings,
  ShieldCheck,
  LogOut,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const SIDEBAR_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard, group: 'Core Intelligence' },
  { id: 'live-monitoring', label: 'Live Monitoring', icon: Activity, group: 'Core Intelligence' },
  { id: 'investigation-center', label: 'Investigation Center', icon: SearchCheck, group: 'Core Intelligence' },
  { id: 'multi-agent', label: 'Multi-Agent Activity', icon: Bot, group: 'Core Intelligence' },
  { id: 'domain-explorer', label: 'Domain Explorer', icon: Layers, group: 'Core Intelligence' },
  { id: 'incident-history', label: 'Incident History', icon: History, group: 'Graph & Forensics' },
  { id: 'evidence-graph', label: 'Evidence Graph', icon: Share2, group: 'Graph & Forensics' },
  { id: 'dependency-explorer', label: 'Dependency Explorer', icon: GitBranch, group: 'Graph & Forensics' },
  { id: 'causal-timeline', label: 'Causal Timeline', icon: Clock, group: 'Graph & Forensics' },
  { id: 'early-warnings', label: 'Early Warnings', icon: AlertTriangle, group: 'Graph & Forensics' },
  { id: 'cross-domain', label: 'Cross-Domain Intelligence', icon: Network, group: 'Graph & Forensics' },
  { id: 'knowledge-base', label: 'Knowledge Base', icon: BookOpen, group: 'Graph & Forensics' },
  { id: 'replay', label: 'Investigation Replay', icon: PlayCircle, group: 'Interactive & Reports' },
  { id: 'ai-chat', label: 'AI Investigation Chat', icon: MessageSquare, group: 'Interactive & Reports' },
  { id: 'reports', label: 'Reports & Analytics', icon: FileBarChart, group: 'Interactive & Reports' },
  { id: 'feedback', label: 'Human Feedback', icon: ThumbsUp, group: 'Operations & Governance' },
  { id: 'data-sources', label: 'Data Sources', icon: Database, group: 'Operations & Governance' },
  { id: 'settings', label: 'Settings', icon: Settings, group: 'Operations & Governance' },
] as const;

export type PageId = (typeof SIDEBAR_ITEMS)[number]['id'] | 'profile';

interface Props {
  activePage: PageId;
  onSelect: (id: PageId) => void;
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

const GROUPS = [
  'Core Intelligence',
  'Graph & Forensics',
  'Interactive & Reports',
  'Operations & Governance',
] as const;

export const Sidebar: React.FC<Props> = ({ activePage, onSelect, mobileOpen = false, onCloseMobile }) => {
  const { user, logout } = useAuth();

  const content = (
    <div className="flex flex-col h-full bg-navy-900/95 backdrop-blur-xl border-r border-navy-700/70">
      <div className="p-4 border-b border-navy-700/70 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-cyan-500 via-sky-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-cyan-500/25">
            <ShieldCheck className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="text-sm font-extrabold tracking-tight text-white">ROOTSENSE AI</div>
            <div className="text-[10px] text-cyan-400 font-semibold uppercase tracking-widest">Level 1 Read-Only</div>
          </div>
        </div>
        {onCloseMobile && (
          <button onClick={onCloseMobile} className="md:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-navy-800">
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      <nav className="flex-1 overflow-y-auto p-3 space-y-4">
        {GROUPS.map((group) => (
          <div key={group}>
            <div className="px-2.5 mb-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-500">
              {group}
            </div>
            <div className="space-y-0.5">
              {SIDEBAR_ITEMS.filter((i) => i.group === group).map((item) => {
                const Icon = item.icon;
                const active = activePage === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => {
                      onSelect(item.id);
                      onCloseMobile?.();
                    }}
                    className={`relative w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition-colors ${
                      active ? 'text-cyan-200' : 'text-slate-400 hover:text-slate-100 hover:bg-navy-800/60'
                    }`}
                  >
                    {active && (
                      <motion.div
                        layoutId="activeNavPill"
                        transition={{ type: 'spring', stiffness: 380, damping: 32 }}
                        className="absolute inset-0 rounded-lg bg-gradient-to-r from-cyan-500/20 to-indigo-500/15 border border-cyan-500/35"
                      />
                    )}
                    <Icon className={`relative z-10 w-4 h-4 shrink-0 ${active ? 'text-cyan-400' : 'text-slate-500'}`} />
                    <span className="relative z-10 truncate">{item.label}</span>
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      <div className="p-3 border-t border-navy-700/70 bg-navy-950/70">
        <div className="flex items-center justify-between gap-2">
          <button
            onClick={() => {
              onSelect('profile');
              onCloseMobile?.();
            }}
            className="flex items-center gap-2.5 min-w-0 text-left hover:opacity-90 transition"
            title="Open User Profile"
          >
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-600 to-cyan-600 flex items-center justify-center text-xs font-bold text-white shrink-0">
              {(user?.full_name || user?.username || 'U').slice(0, 2).toUpperCase()}
            </div>
            <div className="min-w-0">
              <div className="text-xs font-semibold text-white truncate">{user?.full_name || user?.username}</div>
              <div className="text-[10px] text-cyan-400 font-medium">{user?.role} • Profile</div>
            </div>
          </button>
          <button
            onClick={logout}
            title="Sign Out"
            className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-navy-800 transition"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden md:block w-64 shrink-0 h-screen sticky top-0 z-30">{content}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div className="fixed inset-0 bg-black/60 backdrop-blur-sm" onClick={onCloseMobile} />
          <aside className="relative w-64 h-full z-10">{content}</aside>
        </div>
      )}
    </>
  );
};
