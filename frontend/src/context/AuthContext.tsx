import React, {
  useCallback,
  useEffect,
  useState,
} from 'react';
import type { Session } from '@supabase/supabase-js';
import { supabase, isSupabaseConfigured } from '../lib/supabase';
import {
  apiClient,
  setAuthTokenResolver,
  clearAuthTokenResolver,
  type ApiErrorDetail,
} from '../lib/api-client';
import type {
  AuthContextValue,
  AuthUser,
  LoginCredentials,
  SignupCredentials,
  SignupResult,
} from '../types/auth';
import type { User as LocalUser } from '../types';
import { AuthContext } from './auth-context-base';

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [session, setSession] = useState<Session | null>(null);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(() => Boolean(isSupabaseConfigured && supabase));
  const [error, setError] = useState<string | null>(null);

  const clearError = useCallback(() => {
    setError(null);
  }, []);

  // Fetch or sync the local database user entity from FastAPI backend
  const fetchLocalProfile = useCallback(async (currentSession: Session): Promise<LocalUser | null> => {
    try {
      const response = await apiClient.get<LocalUser>('/users/me', {
        headers: {
          Authorization: `Bearer ${currentSession.access_token}`,
        },
      });
      return response.data;
    } catch (err) {
      const apiErr = err as ApiErrorDetail;
      // Do not crash the app if backend user resolution is temporarily delayed
      console.warn('Backend user synchronization status:', apiErr.message || err);
      return null;
    }
  }, []);

  // Sync auth state whenever a valid session is confirmed
  const syncAuthState = useCallback(
    async (activeSession: Session | null) => {
      if (!activeSession?.user) {
        setSession(null);
        setUser(null);
        return;
      }

      setSession(activeSession);
      const localProfile = await fetchLocalProfile(activeSession);

      setUser({
        id: activeSession.user.id,
        email: activeSession.user.email ?? '',
        localUser: localProfile,
        supabaseUser: activeSession.user,
      });
    },
    [fetchLocalProfile]
  );

  // Initialize session and auth listener on mount
  useEffect(() => {
    const client = supabase;
    if (!isSupabaseConfigured || !client) {
      return;
    }

    // Register dynamic token getter for Axios client
    setAuthTokenResolver(async () => {
      try {
        const { data } = await client.auth.getSession();
        return data.session?.access_token ?? null;
      } catch {
        return null;
      }
    });

    let mounted = true;

    // Restore existing session on page load / refresh
    const initSession = async () => {
      try {
        const { data, error: sessionError } = await client.auth.getSession();
        if (sessionError) {
          throw sessionError;
        }

        if (mounted && data.session) {
          await syncAuthState(data.session);
        }
      } catch (err) {
        console.warn('Failed to restore Supabase session:', err);
      } finally {
        if (mounted) {
          setIsLoading(false);
        }
      }
    };

    initSession();

    // Subscribe to auth state changes (login, logout, token refresh)
    const {
      data: { subscription },
    } = client.auth.onAuthStateChange(async (event, newSession) => {
      if (!mounted) return;

      if (event === 'SIGNED_OUT' || !newSession) {
        setSession(null);
        setUser(null);
        setIsLoading(false);
      } else if (event === 'SIGNED_IN' || event === 'TOKEN_REFRESHED' || event === 'USER_UPDATED') {
        await syncAuthState(newSession);
        setIsLoading(false);
      }
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
      clearAuthTokenResolver();
    };
  }, [syncAuthState]);

  // Login handler
  const login = useCallback(
    async ({ email, password }: LoginCredentials): Promise<void> => {
      if (!supabase) {
        throw new Error('Supabase client is not configured.');
      }

      setError(null);
      setIsLoading(true);

      try {
        const { data, error: signInError } = await supabase.auth.signInWithPassword({
          email: email.trim(),
          password,
        });

        if (signInError) {
          throw signInError;
        }

        if (data.session) {
          await syncAuthState(data.session);
        }
      } catch (err: any) {
        const message =
          err?.message === 'Invalid login credentials'
            ? 'Invalid email or password. Please try again.'
            : err?.message || 'Authentication failed. Please try again.';
        setError(message);
        throw new Error(message);
      } finally {
        setIsLoading(false);
      }
    },
    [syncAuthState]
  );

  // Signup handler
  const signup = useCallback(
    async ({ email, password }: SignupCredentials): Promise<SignupResult> => {
      if (!supabase) {
        throw new Error('Supabase client is not configured.');
      }

      setError(null);
      setIsLoading(true);

      try {
        const { data, error: signUpError } = await supabase.auth.signUp({
          email: email.trim(),
          password,
        });

        if (signUpError) {
          throw signUpError;
        }

        const needsEmailConfirmation = !data.session;

        if (data.session) {
          await syncAuthState(data.session);
        }

        return {
          needsEmailConfirmation,
          user: data.user,
        };
      } catch (err: any) {
        const message = err?.message || 'Signup failed. Please try again.';
        setError(message);
        throw new Error(message);
      } finally {
        setIsLoading(false);
      }
    },
    [syncAuthState]
  );

  // Logout handler
  const logout = useCallback(async (): Promise<void> => {
    if (!supabase) return;

    setIsLoading(true);
    try {
      await supabase.auth.signOut();
    } catch (err) {
      console.warn('Error during Supabase signOut:', err);
    } finally {
      setSession(null);
      setUser(null);
      setError(null);
      setIsLoading(false);
    }
  }, []);

  const refreshProfile = useCallback(async (): Promise<void> => {
    if (session) {
      const localProfile = await fetchLocalProfile(session);
      if (user) {
        setUser({ ...user, localUser: localProfile });
      }
    }
  }, [session, user, fetchLocalProfile]);

  const value: AuthContextValue = {
    user,
    session,
    isLoading,
    isAuthenticated: Boolean(session && user),
    error,
    login,
    signup,
    logout,
    clearError,
    refreshProfile,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
