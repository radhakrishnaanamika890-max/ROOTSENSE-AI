const TOKEN_KEY = 'rootsense_token';
const REFRESH_KEY = 'rootsense_refresh_token';

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY);
}

export function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_KEY) || sessionStorage.getItem(REFRESH_KEY);
}

export function setTokens(accessToken: string | null, refreshToken?: string | null, rememberMe = true): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
  sessionStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(REFRESH_KEY);

  if (accessToken) {
    const store = rememberMe ? localStorage : sessionStorage;
    store.setItem(TOKEN_KEY, accessToken);
    if (refreshToken) {
      store.setItem(REFRESH_KEY, refreshToken);
    }
  }
}

async function tryRefreshToken(): Promise<boolean> {
  const rt = getRefreshToken();
  if (!rt) return false;
  try {
    const res = await fetch('/api/auth/refresh', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: rt }),
    });
    if (!res.ok) return false;
    const data = await res.json();
    const remember = Boolean(localStorage.getItem(REFRESH_KEY));
    setTokens(data.access_token, data.refresh_token, remember);
    return true;
  } catch {
    return false;
  }
}

async function apiFetch<T>(path: string, options: RequestInit = {}, retryOn401 = true): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  const res = await fetch(path, { ...options, headers });
  if (res.status === 401 && retryOn401 && !path.startsWith('/api/auth/login') && !path.startsWith('/api/auth/refresh')) {
    const refreshed = await tryRefreshToken();
    if (refreshed) {
      return apiFetch<T>(path, options, false);
    }
    setTokens(null);
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const msg = typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail || res.statusText);
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  login: (email: string, password: string, remember_me = false) =>
    apiFetch<{ access_token: string; refresh_token: string; user: any }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password, remember_me }),
    }),
  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    confirm_password: string;
    accept_terms: boolean;
  }) =>
    apiFetch<{ access_token: string; refresh_token: string; token_type: string; role: string; user: any; message: string }>(
      '/api/auth/register',
      {
        method: 'POST',
        body: JSON.stringify(payload),
      }
    ),
  changePassword: (current_password: string, new_password: string, confirm_password: string) =>
    apiFetch<any>('/api/auth/change-password', {
      method: 'POST',
      body: JSON.stringify({ current_password, new_password, confirm_password }),
    }),
  logout: (refresh_token: string | null) =>
    apiFetch<any>('/api/auth/logout', { method: 'POST', body: JSON.stringify({ refresh_token }) }),
  logoutAll: () => apiFetch<any>('/api/auth/logout-all', { method: 'POST' }),
  updatePreferences: (payload: { theme?: 'dark' | 'light'; favorite_incidents?: number[]; dashboard_widgets?: string[] }) =>
    apiFetch<any>('/api/auth/preferences', { method: 'PUT', body: JSON.stringify(payload) }),
  me: () => apiFetch<any>('/api/auth/me'),
  securityStatus: () => apiFetch<any>('/api/security/status'),
  health: () => apiFetch<any>('/api/health'),
  dbHealth: () => apiFetch<any>('/api/health/db'),
  analytics: () => apiFetch<any>('/api/analytics'),
  updateThresholds: (domainKey: string, payload: { metric_name: string; warn_threshold: number; crit_threshold: number }) =>
    apiFetch<any>(`/api/domains/${domainKey}/thresholds`, { method: 'POST', body: JSON.stringify(payload) }),
  overview: () => apiFetch<any>('/api/overview'),
  domains: () => apiFetch<{ domains: any[] }>('/api/domains'),
  monitoring: (domainKey: string) => apiFetch<any>(`/api/monitoring/${domainKey}`),
  simControl: (payload: any) =>
    apiFetch<any>('/api/simulation/control', { method: 'POST', body: JSON.stringify(payload) }),
  runInvestigation: (payload: any) =>
    apiFetch<any>('/api/investigations/run', { method: 'POST', body: JSON.stringify(payload) }),
  listInvestigations: (params?: {
    domain_key?: string;
    severity?: string;
    search?: string;
    start_date?: string;
    end_date?: string;
    favorites_only?: boolean;
  }) => {
    const qs = new URLSearchParams();
    if (params?.domain_key) qs.set('domain_key', params.domain_key);
    if (params?.severity) qs.set('severity', params.severity);
    if (params?.search) qs.set('search', params.search);
    if (params?.start_date) qs.set('start_date', params.start_date);
    if (params?.end_date) qs.set('end_date', params.end_date);
    if (params?.favorites_only) qs.set('favorites_only', 'true');
    const q = qs.toString();
    return apiFetch<{ incidents: any[] }>(`/api/investigations${q ? '?' + q : ''}`);
  },
  getInvestigation: (id: number) => apiFetch<any>(`/api/investigations/${id}`),
  toggleFavorite: (id: number) => apiFetch<any>(`/api/investigations/${id}/favorite`, { method: 'POST' }),
  whatIf: (id: number, excluded_metric: string) =>
    apiFetch<any>(`/api/investigations/${id}/what-if`, {
      method: 'POST',
      body: JSON.stringify({ excluded_metric }),
    }),
  chat: (id: number, question: string) =>
    apiFetch<any>(`/api/investigations/${id}/chat`, {
      method: 'POST',
      body: JSON.stringify({ question }),
    }),
  compareInvestigations: (leftId: number, rightId: number) =>
    apiFetch<any>(`/api/investigations/compare?left_id=${leftId}&right_id=${rightId}`),
  crossDomain: () => apiFetch<any>('/api/cross-domain'),
  history: (domainKey?: string) =>
    apiFetch<{ historical_incidents: any[] }>(`/api/history${domainKey ? '?domain_key=' + domainKey : ''}`),
  listFeedback: () => apiFetch<{ feedback: any[] }>('/api/feedback'),
  submitFeedback: (payload: any) =>
    apiFetch<any>('/api/feedback', { method: 'POST', body: JSON.stringify(payload) }),
  notifications: () => apiFetch<{ notifications: any[] }>('/api/notifications'),
  auditLogs: () => apiFetch<{ audit_logs: any[] }>('/api/audit-logs'),
  aiSettings: () => apiFetch<any>('/api/settings/ai'),
  updateAiSettings: (ai_provider: string) =>
    apiFetch<any>('/api/settings/ai', { method: 'POST', body: JSON.stringify({ ai_provider }) }),
  downloadReport: async (incidentId: number, format: 'pdf' | 'json' | 'csv', incidentCode: string) => {
    const token = getToken();
    const res = await fetch(`/api/reports/${incidentId}/${format}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error('Report download failed');
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${incidentCode}_report.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  },
};
