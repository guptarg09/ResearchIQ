import type { Session, User as SupabaseUser } from '@supabase/supabase-js';
import type { User as LocalUser } from './index';

export interface AuthUser {
  id: string; // Supabase user UUID
  email: string;
  localUser?: LocalUser | null;
  supabaseUser: SupabaseUser;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface SignupCredentials {
  email: string;
  password: string;
  confirmPassword?: string;
}

export interface SignupResult {
  needsEmailConfirmation: boolean;
  user: SupabaseUser | null;
}

export interface AuthContextValue {
  user: AuthUser | null;
  session: Session | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  error: string | null;
  login: (credentials: LoginCredentials) => Promise<void>;
  signup: (credentials: SignupCredentials) => Promise<SignupResult>;
  logout: () => Promise<void>;
  clearError: () => void;
  refreshProfile: () => Promise<void>;
}

