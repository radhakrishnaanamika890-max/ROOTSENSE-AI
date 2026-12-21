import React, { createContext, useContext, useEffect, useState } from 'react';
import { api, getRefreshToken, getToken, setTokens } from '../services/api';
import { User } from '../types';

interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
  confirm_password: string;
  accept_terms: boolean;
}

interface AuthCtx {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string, rememberMe?: boolean) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  logout: () => Promise<void>;
  logoutAll: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthCtx>({
  user: null,
  loading: true,
  login: async () => {},
  register: async () => {},
  logout: async () => {},
  logoutAll: async () => {},
  refreshUser: async () => {},
});

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = async () => {
    const u = await api.me();
    setUser(u);
  };

  useEffect(() => {
    const t = getToken();
    if (!t) {
      setLoading(false);
      return;
    }
    api
      .me()
      .then((u) => setUser(u))
      .catch(() => setTokens(null))
      .finally(() => setLoading(false));
  }, []);

  const login = async (email: string, password: string, rememberMe = false) => {
    const res = await api.login(email, password, rememberMe);
    setTokens(res.access_token, res.refresh_token, rememberMe);
    setUser(res.user);
  };

  const register = async (payload: RegisterPayload) => {
    const res = await api.register(payload);
    setTokens(res.access_token, res.refresh_token, true);
    setUser(res.user);
  };

  const logout = async () => {
    try {
      await api.logout(getRefreshToken());
    } catch {}
    setTokens(null);
    setUser(null);
  };

  const logoutAll = async () => {
    try {
      await api.logoutAll();
    } catch {}
    setTokens(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, logoutAll, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
