import React, { useState } from 'react';
import { KeyRound, LogOut, Mail, Star, Sun, Moon } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import { IncidentSummary } from '../types';

interface Props {
  incidents: IncidentSummary[];
  themeMode: 'dark' | 'light';
  onToggleTheme: () => void;
  onSelectIncident: (id: number) => void;
}

export const ProfilePage: React.FC<Props> = ({ incidents, themeMode, onToggleTheme, onSelectIncident }) => {
  const { user, logoutAll } = useAuth();
  const [curPwd, setCurPwd] = useState('');
  const [newPwd, setNewPwd] = useState('');
  const [confPwd, setConfPwd] = useState('');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);

  if (!user) return null;

  const favIds = user.preferences?.favorite_incidents || [];
  const favIncidents = incidents.filter((i) => favIds.includes(i.id));

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg('');
    setErr('');
    if (newPwd !== confPwd) {
      setErr('New passwords do not match.');
      return;
    }
    setBusy(true);
    try {
      const res = await api.changePassword(curPwd, newPwd, confPwd);
      setMsg(res.message);
      setCurPwd('');
      setNewPwd('');
      setConfPwd('');
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl p-6 flex flex-wrap items-center justify-between gap-6">
        <div className="flex items-center gap-4">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-cyan-500 via-sky-500 to-indigo-600 flex items-center justify-center text-xl font-extrabold text-white shadow-lg shadow-cyan-500/25">
            {(user.full_name || user.username).slice(0, 2).toUpperCase()}
          </div>
          <div>
            <div className="flex items-center gap-2.5">
              <h2 className="text-lg font-bold text-white">{user.full_name || user.username}</h2>
              <span className="px-2.5 py-0.5 rounded-full bg-indigo-500/20 border border-indigo-500/35 text-[11px] font-semibold text-indigo-300">
                {user.role}
              </span>
            </div>
            <div className="text-xs text-slate-300 flex items-center gap-2 mt-1">
              <Mail className="w-3.5 h-3.5 text-cyan-400" />
              <span>{user.email}</span>
            </div>
            <div className="text-[11px] text-slate-400 mt-1.5 font-mono">
              Created: {user.created_at ? new Date(user.created_at).toLocaleString() : 'N/A'} • Last Login:{' '}
              {user.last_login ? new Date(user.last_login).toLocaleString() : 'Current session'}
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={onToggleTheme}
            className="px-3.5 py-2 rounded-xl bg-navy-900 border border-navy-700 text-xs font-semibold text-slate-200 flex items-center gap-1.5"
          >
            {themeMode === 'dark' ? <Sun className="w-3.5 h-3.5 text-amber-300" /> : <Moon className="w-3.5 h-3.5 text-indigo-300" />}
            {themeMode === 'dark' ? 'Light Mode' : 'Dark Mode'}
          </button>
          <button
            onClick={logoutAll}
            className="px-3.5 py-2 rounded-xl bg-rose-600/20 hover:bg-rose-600/30 border border-rose-500/40 text-rose-300 text-xs font-semibold flex items-center gap-1.5"
          >
            <LogOut className="w-3.5 h-3.5" /> Logout All Sessions
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={handleChangePassword} className="glass-card rounded-2xl p-5 space-y-3.5 text-xs">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-cyan-400" /> Change Password
          </h3>
          {msg && <div className="p-2.5 rounded-lg bg-emerald-500/15 text-emerald-300">{msg}</div>}
          {err && <div className="p-2.5 rounded-lg bg-rose-500/15 text-rose-300">{err}</div>}
          <input
            type="password"
            required
            placeholder="Current password"
            value={curPwd}
            onChange={(e) => setCurPwd(e.target.value)}
            className="w-full px-3 py-2 rounded-xl bg-navy-900 border border-navy-700 text-white"
          />
          <input
            type="password"
            required
            placeholder="New password (min 8 chars)"
            value={newPwd}
            onChange={(e) => setNewPwd(e.target.value)}
            className="w-full px-3 py-2 rounded-xl bg-navy-900 border border-navy-700 text-white"
          />
          <input
            type="password"
            required
            placeholder="Confirm new password"
            value={confPwd}
            onChange={(e) => setConfPwd(e.target.value)}
            className="w-full px-3 py-2 rounded-xl bg-navy-900 border border-navy-700 text-white"
          />
          <button
            type="submit"
            disabled={busy}
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 text-white font-semibold"
          >
            {busy ? 'Updating...' : 'Update Password'}
          </button>
        </form>

        <div className="glass-card rounded-2xl p-5 text-xs space-y-3">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Star className="w-4 h-4 text-amber-400" /> Favorite Investigations ({favIncidents.length})
          </h3>
          {favIncidents.length === 0 ? (
            <div className="text-slate-400 py-8 text-center">
              Star any investigation in Incident History to pin it here.
            </div>
          ) : (
            <div className="space-y-2">
              {favIncidents.map((inc) => (
                <button
                  key={inc.id}
                  onClick={() => onSelectIncident(inc.id)}
                  className="w-full text-left p-3 rounded-xl bg-navy-900 hover:bg-navy-800 border border-navy-700 flex items-center justify-between"
                >
                  <div>
                    <span className="font-mono text-cyan-400 mr-2">{inc.incident_code}</span>
                    <span className="font-semibold text-white">{inc.title}</span>
                  </div>
                  <span className="text-emerald-300 font-bold">{Math.round(inc.confidence_score * 100)}%</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
