'use client';

import { useState, useCallback } from 'react';
import { completeSignup, SignupResponse, setAuthToken, setUserInfo } from '../lib/auth';

export function useSignup() {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<SignupResponse | null>(null);

  const signup = useCallback(
    async (
      token: string,
      tenantName: string,
      storeName: string,
      address?: string,
      phone?: string
    ) => {
      setIsLoading(true);
      setError(null);

      try {
        const response = await completeSignup(token, tenantName, storeName, address, phone);
        
        // Store auth info
        setAuthToken(token);
        setUserInfo({
          id: response.user_id,
          email: response.tenant_info.email || '',
          role: response.user_role,
          tenant_id: response.tenant_id,
          tenant_name: response.tenant_info.name || '',
        });

        setData(response);
        return response;
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : 'Signup failed';
        setError(errorMessage);
        throw err;
      } finally {
        setIsLoading(false);
      }
    },
    []
  );

  return {
    signup,
    isLoading,
    error,
    data,
  };
}
