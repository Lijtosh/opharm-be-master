/**
 * Authentication utility functions
 */

export interface SignupResponse {
  message: string;
  tenant_id: string;
  user_id: string;
  store_id: string;
  user_role: string;
  subscription: Record<string, any>;
  tenant_info: Record<string, any>;
}

export interface AuthUser {
  id: string;
  email: string;
  role: string;
  tenant_id: string;
  tenant_name: string;
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

/**
 * Store auth token in localStorage
 */
export function setAuthToken(token: string): void {
  if (typeof window !== 'undefined') {
    localStorage.setItem('auth_token', token);
  }
}

/**
 * Get auth token from localStorage
 */
export function getAuthToken(): string | null {
  if (typeof window !== 'undefined') {
    return localStorage.getItem('auth_token');
  }
  return null;
}

/**
 * Clear auth token
 */
export function clearAuthToken(): void {
  if (typeof window !== 'undefined') {
    localStorage.removeItem('auth_token');
  }
}

/**
 * Store user info in localStorage
 */
export function setUserInfo(user: AuthUser): void {
  if (typeof window !== 'undefined') {
    localStorage.setItem('user_info', JSON.stringify(user));
  }
}

/**
 * Get user info from localStorage
 */
export function getUserInfo(): AuthUser | null {
  if (typeof window !== 'undefined') {
    const userInfo = localStorage.getItem('user_info');
    return userInfo ? JSON.parse(userInfo) : null;
  }
  return null;
}

/**
 * Clear user info
 */
export function clearUserInfo(): void {
  if (typeof window !== 'undefined') {
    localStorage.removeItem('user_info');
  }
}

/**
 * Complete signup process
 */
export async function completeSignup(
  token: string,
  tenantName: string,
  storeName: string,
  address?: string,
  phone?: string
): Promise<SignupResponse> {
  const response = await fetch(`${API_BASE_URL}/signup/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify({
      tenant_name: tenantName,
      store_name: storeName,
      address,
      phone,
    }),
  });

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.error || 'Signup failed');
  }

  return response.json();
}

/**
 * Get current user profile
 */
export async function getUserProfile(token: string): Promise<{ user: AuthUser; tenant: Record<string, any> }> {
  const response = await fetch(`${API_BASE_URL}/user/profile/`, {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error('Failed to fetch user profile');
  }

  return response.json();
}

/**
 * Check auth status
 */
export async function checkAuthStatus(token?: string): Promise<{
  authenticated: boolean;
  requires_signup: boolean;
  user_id?: string;
  tenant_id?: string;
  oauth_user?: Record<string, any>;
}> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}/auth/status/`, {
    headers,
  });

  if (!response.ok) {
    throw new Error('Failed to check auth status');
  }

  return response.json();
}

/**
 * Get redirect URL based on user role
 */
export function getRedirectUrl(userRole: string): string {
  const roleRedirects: Record<string, string> = {
    'patient': '/dashboard/patient',
    'doctor': '/dashboard/doctor',
    'provider': '/dashboard/provider',
    'admin': '/dashboard/admin',
    'pharmacist': '/dashboard/admin',
    'cashier': '/dashboard/admin',
  };

  return roleRedirects[userRole] || '/dashboard';
}

/**
 * Logout user
 */
export function logout(): void {
  clearAuthToken();
  clearUserInfo();
  if (typeof window !== 'undefined') {
    window.location.href = '/auth/login';
  }
}
