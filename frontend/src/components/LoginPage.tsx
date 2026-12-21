import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  ShieldCheck,
  Lock,
  AlertCircle,
  Eye,
  EyeOff,
  ArrowLeft,
  Sparkles,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

type AuthView = 'login' | 'register';

function getPasswordStrength(pwd: string): { label: string; score: number; color: string } {
  let score = 0;
  if (pwd.length >= 8) score++;
  if (/[A-Z]/.test(pwd) && /[a-z]/.test(pwd)) score++;
  if (/[0-9]/.test(pwd)) score++;
  if (/[^A-Za-z0-9]/.test(pwd)) score++;
  if (score <= 1) return { label: 'Weak', score: 25, color: 'bg-rose-500' };
  if (score === 2) return { label: 'Fair', score: 50, color: 'bg-amber-400' };
  if (score === 3) return { label: 'Good', score: 75, color: 'bg-cyan-400' };
  return { label: 'Strong', score: 100, color: 'bg-emerald-400' };
}

export const LoginPage: React.FC = () => {
  const { login, register } = useAuth();
  const [view, setView] = useState<AuthView>('login');

  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(false);
  const [acceptTerms, setAcceptTerms] = useState(false);
  const [showPwd, setShowPwd] = useState(false);
  const [showRecoveryNote, setShowRecoveryNote] = useState(false);

  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const strength = getPasswordStrength(password);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await login(email.trim(), password, rememberMe);
    } catch (err: any) {
      setError(err.message || 'Invalid email or password');
    } finally {
      setBusy(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    if (!acceptTerms) {
      setError('Please accept the Terms of Service and Privacy Policy.');
      return;
    }
    setBusy(true);
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        confirm_password: confirmPassword,
        accept_terms: acceptTerms,
      });
    } catch (err: any) {
      setError(err.message || 'Registration failed');
    } finally {
      setBusy(false);
    }
  };

  const switchView = (next: AuthView) => {
    setError('');
    setShowRecoveryNote(false);
    setView(next);
  };

  return (
    <div className="min-h-screen bg-navy-950 grid grid-cols-1 lg:grid-cols-2 relative overflow-hidden">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_15%_20%,rgba(6,182,212,0.16),transparent_42%),radial-gradient(circle_at_85%_80%,rgba(99,102,241,0.18),transparent_45%)]" />

      {/* Left Side: ROOTSENSE AI Branding & Animated Network Visualization */}
      <div className="relative z-10 hidden lg:flex flex-col justify-between p-12 border-r border-navy-800/80 bg-gradient-to-br from-navy-900/80 via-navy-950/90 to-indigo-950/30">
        <div>
          <div className="flex items-center gap-3 mb-8">
            <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-cyan-500 via-sky-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-cyan-500/25">
              <ShieldCheck className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-extrabold tracking-tight text-white">ROOTSENSE AI</h1>
              <p className="text-xs text-cyan-400 font-semibold uppercase tracking-widest">Multi-Domain Agentic Intelligence</p>
            </div>
          </div>

          <h2 className="text-3xl font-extrabold text-white leading-tight max-w-lg">
            One Intelligence Platform. Multiple Domains.{' '}
            <span className="bg-gradient-to-r from-cyan-400 via-sky-300 to-indigo-400 bg-clip-text text-transparent">
              Evidence-Driven Root Cause Discovery.
            </span>
          </h2>
          <p className="text-sm text-slate-400 mt-4 max-w-md leading-relaxed">
            13 specialized LangGraph agents correlate telemetry, logs, and component dependencies across 13 operational domains—with strict Level 1 Read-Only safety.
          </p>
        </div>

        {/* Animated Network SVG */}
        <div className="my-8 relative h-64 rounded-2xl border border-cyan-500/20 bg-navy-950/60 overflow-hidden flex items-center justify-center">
          <svg viewBox="0 0 420 200" className="w-full h-full">
            <defs>
              <linearGradient id="netLine" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#06b6d4" stopOpacity="0.2" />
                <stop offset="50%" stopColor="#6366f1" stopOpacity="0.8" />
                <stop offset="100%" stopColor="#06b6d4" stopOpacity="0.2" />
              </linearGradient>
            </defs>
            {[
              [70, 50, 210, 100],
              [70, 150, 210, 100],
              [210, 100, 340, 45],
              [210, 100, 340, 155],
              [140, 35, 210, 100],
              [140, 165, 210, 100],
            ].map(([x1, y1, x2, y2], idx) => (
              <motion.line
                key={idx}
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                stroke="url(#netLine)"
                strokeWidth="2"
                initial={{ opacity: 0.3 }}
                animate={{ opacity: [0.3, 0.9, 0.3] }}
                transition={{ duration: 3 + idx * 0.4, repeat: Infinity }}
              />
            ))}
            {[
              { x: 70, y: 50, label: 'Metrics' },
              { x: 70, y: 150, label: 'Logs' },
              { x: 140, y: 35, label: 'Events' },
              { x: 140, y: 165, label: 'Topology' },
              { x: 210, y: 100, label: 'LangGraph Core', primary: true },
              { x: 340, y: 45, label: 'Root Cause' },
              { x: 340, y: 155, label: 'Confidence' },
            ].map((n, i) => (
              <g key={i}>
                <motion.circle
                  cx={n.x}
                  cy={n.y}
                  r={n.primary ? 16 : 9}
                  fill={n.primary ? '#0891b2' : '#1e293b'}
                  stroke={n.primary ? '#22d3ee' : '#6366f1'}
                  strokeWidth="2"
                  animate={{ scale: [1, 1.08, 1] }}
                  transition={{ duration: 2.4, delay: i * 0.2, repeat: Infinity }}
                />
                <text x={n.x} y={n.y + (n.primary ? 28 : 20)} textAnchor="middle" fill="#cbd5e1" fontSize="9" fontFamily="Inter, sans-serif">
                  {n.label}
                </text>
              </g>
            ))}
          </svg>
        </div>

        <div className="flex items-center gap-3 text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/25 rounded-xl px-4 py-3">
          <Lock className="w-4 h-4 shrink-0" />
          <span>Level 1 – Read-Only Diagnosis Guaranteed • Zero Auto-Remediation • Bcrypt & JWT Protected</span>
        </div>
      </div>

      {/* Right Side: Glassmorphic Authentication Card */}
      <div className="relative z-10 flex items-center justify-center p-6 sm:p-10">
        <motion.div
          key={view}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.2 }}
          className="w-full max-w-md glass-card rounded-2xl p-8 border border-cyan-500/25"
        >
          <div className="flex items-center gap-2.5 mb-5 lg:hidden">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-cyan-500 to-indigo-600 flex items-center justify-center">
              <ShieldCheck className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="text-base font-extrabold text-white">ROOTSENSE AI</div>
              <div className="text-[10px] text-cyan-400">Evidence-Driven Root Cause Intelligence</div>
            </div>
          </div>

          <h2 className="text-xl font-bold text-white mb-1">
            {view === 'login' ? 'Sign in to ROOTSENSE AI' : 'Create your ROOTSENSE account'}
          </h2>
          <p className="text-xs text-slate-400 mb-5">
            {view === 'login'
              ? 'Access multi-domain root cause investigations with your email and password.'
              : 'Create an Investigator account and enter your workspace immediately.'}
          </p>

          {error && (
            <div className="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {view === 'login' ? (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Email Address</label>
                <input
                  type="text"
                  required
                  autoComplete="email"
                  placeholder="name@company.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-navy-900/90 border border-navy-700 text-sm text-white focus:outline-none focus:border-cyan-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Password</label>
                <div className="relative">
                  <input
                    type={showPwd ? 'text' : 'password'}
                    required
                    autoComplete="current-password"
                    placeholder="Enter your password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full px-3.5 py-2.5 pr-10 rounded-xl bg-navy-900/90 border border-navy-700 text-sm text-white focus:outline-none focus:border-cyan-500"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPwd(!showPwd)}
                    className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-200"
                    aria-label="Toggle password visibility"
                  >
                    {showPwd ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between text-xs">
                <label className="flex items-center gap-2 text-slate-300 cursor-pointer">
                  <input type="checkbox" checked={rememberMe} onChange={(e) => setRememberMe(e.target.checked)} />
                  <span>Remember me</span>
                </label>
                <button
                  type="button"
                  onClick={() => setShowRecoveryNote(!showRecoveryNote)}
                  className="text-slate-400 hover:text-cyan-300"
                >
                  Password help?
                </button>
              </div>

              {showRecoveryNote && (
                <div className="p-3 rounded-xl bg-navy-900/90 border border-navy-700 text-[11px] text-slate-300">
                  Email-based password recovery is unavailable because no external email service is configured. Contact a system Administrator for password reset assistance, or use Change Password inside your Profile once signed in.
                </div>
              )}

              <button
                type="submit"
                disabled={busy}
                className="w-full py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-white font-bold text-sm shadow-lg shadow-cyan-500/20 transition disabled:opacity-50"
              >
                {busy ? 'Signing in...' : 'Sign In'}
              </button>

              <div className="pt-3 border-t border-navy-800 flex items-center justify-between text-xs text-slate-400">
                <span>New to ROOTSENSE AI?</span>
                <button type="button" onClick={() => switchView('register')} className="text-cyan-400 font-semibold hover:underline">
                  Create account
                </button>
              </div>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="space-y-3.5">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Full Name</label>
                <input
                  type="text"
                  required
                  placeholder="Priya Nair"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full px-3.5 py-2 rounded-xl bg-navy-900/90 border border-navy-700 text-sm text-white focus:outline-none focus:border-cyan-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Email Address</label>
                <input
                  type="email"
                  required
                  placeholder="name@company.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full px-3.5 py-2 rounded-xl bg-navy-900/90 border border-navy-700 text-sm text-white focus:outline-none focus:border-cyan-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Password</label>
                <div className="relative">
                  <input
                    type={showPwd ? 'text' : 'password'}
                    required
                    placeholder="Minimum 8 characters"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full px-3.5 py-2 pr-10 rounded-xl bg-navy-900/90 border border-navy-700 text-sm text-white focus:outline-none focus:border-cyan-500"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPwd(!showPwd)}
                    className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-200"
                    aria-label="Toggle password visibility"
                  >
                    {showPwd ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
                {password && (
                  <div className="mt-1.5">
                    <div className="flex justify-between text-[10px] text-slate-400 mb-1">
                      <span>Password strength</span>
                      <span className="font-semibold text-slate-200">{strength.label}</span>
                    </div>
                    <div className="w-full h-1.5 rounded-full bg-navy-800 overflow-hidden">
                      <div className={`h-full ${strength.color} transition-all`} style={{ width: `${strength.score}%` }} />
                    </div>
                  </div>
                )}
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Confirm Password</label>
                <input
                  type={showPwd ? 'text' : 'password'}
                  required
                  placeholder="Re-enter password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  className="w-full px-3.5 py-2 rounded-xl bg-navy-900/90 border border-navy-700 text-sm text-white focus:outline-none focus:border-cyan-500"
                />
              </div>

              <label className="flex items-start gap-2 text-[11px] text-slate-300 cursor-pointer pt-1">
                <input type="checkbox" checked={acceptTerms} onChange={(e) => setAcceptTerms(e.target.checked)} className="mt-0.5" />
                <span>
                  I accept the <span className="text-cyan-400">Terms of Service</span> and <span className="text-cyan-400">Privacy Policy</span> (Level 1 Read-Only operational diagnostics).
                </span>
              </label>

              <button
                type="submit"
                disabled={busy}
                className="w-full py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-white font-bold text-sm shadow-lg shadow-cyan-500/20 transition disabled:opacity-50"
              >
                {busy ? 'Creating Account...' : 'Create Account'}
              </button>

              <div className="pt-2 text-center">
                <button type="button" onClick={() => switchView('login')} className="text-xs text-cyan-400 hover:underline inline-flex items-center gap-1">
                  <ArrowLeft className="w-3.5 h-3.5" /> Back to login
                </button>
              </div>
            </form>
          )}

          <div className="mt-5 pt-3 border-t border-navy-800/70 flex items-center justify-center gap-1.5 text-[10px] text-slate-500">
            <Sparkles className="w-3 h-3 text-cyan-500" />
            <span>Protected by bcrypt password hashing, JWT refresh rotation & RBAC</span>
          </div>
        </motion.div>
      </div>
    </div>
  );
};
