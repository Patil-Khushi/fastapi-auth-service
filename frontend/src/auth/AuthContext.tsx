import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import * as authApi from '../api/auth';
import { setAccessToken } from '../api/client';
import { storeAccessToken, clearAccessToken } from './tokenStore';
import type { User, LoginRequest, RegisterRequest } from '../api/types';

interface AuthContextValue {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (data: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Attempt silent refresh on mount to restore session.
  // The backend refresh endpoint reads the httpOnly cookie (which carries the
  // remember_me-aware lifetime set at login/rotation), so no extra flag is
  // needed here — the cookie presence is sufficient.
  useEffect(() => {
    let cancelled = false;
    authApi
      .refresh()
      .then((tokens) => {
        if (cancelled) return;
        storeAccessToken(tokens.accessToken);
        setAccessToken(tokens.accessToken);
        return authApi.me();
      })
      .then((fetchedUser) => {
        if (cancelled || !fetchedUser) return;
        setUser(fetchedUser);
      })
      .catch(() => {
        if (cancelled) return;
        clearAccessToken();
        setAccessToken(null);
        setUser(null);
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // login — passes rememberMe through to the API so the backend can apply
  // the extended refresh-token TTL and set the correct cookie max_age.
  const login = useCallback(async (data: LoginRequest) => {
    const { tokens, user: loggedInUser } = await authApi.login(data);
    storeAccessToken(tokens.accessToken);
    setAccessToken(tokens.accessToken);
    setUser(loggedInUser);
  }, []);

  const register = useCallback(async (data: RegisterRequest) => {
    const { tokens, user: registeredUser } = await authApi.register(data);
    storeAccessToken(tokens.accessToken);
    setAccessToken(tokens.accessToken);
    setUser(registeredUser);
  }, []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } finally {
      clearAccessToken();
      setAccessToken(null);
      setUser(null);
    }
  }, []);

  const refresh = useCallback(async () => {
    const tokens = await authApi.refresh();
    storeAccessToken(tokens.accessToken);
    setAccessToken(tokens.accessToken);
    const fetchedUser = await authApi.me();
    setUser(fetchedUser);
  }, []);

  const value: AuthContextValue = {
    user,
    isAuthenticated: user !== null,
    isLoading,
    login,
    register,
    logout,
    refresh,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}
