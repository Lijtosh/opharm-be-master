'use client';

import { useEffect, useState, useCallback } from 'react';
import {
  getAuthToken,
  setAuthToken,
  getUserInfo,
  setUserInfo,
  AuthUser,
  checkAuthStatus,
  logout,
} from '../lib/auth';

export function useAuth() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const checkAuth = useCallback(async () => {
    try {
      const token = getAuthToken();
      if (!token) {
        setUser(null);
        setIsLoading(false);
        return;
      }

      const status = await checkAuthStatus(token);
      if (status.authenticated && !status.requires_signup) {
        const userInfo = getUserInfo();
        if (userInfo) {
          setUser(userInfo);
        }
      } else {
        setUser(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Auth check failed');
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  return {
    user,
    isLoading,
    error,
    isAuthenticated: !!user,
    logout,
    refetch: checkAuth,
  };
}
