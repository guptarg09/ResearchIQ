import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

export interface ApiErrorDetail {
  message: string;
  statusCode?: number;
  details?: unknown;
}

export class ApiError extends Error implements ApiErrorDetail {
  statusCode?: number;
  details?: unknown;

  constructor(message: string, statusCode?: number, details?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.statusCode = statusCode;
    this.details = details;
  }
}

// Dynamic token resolver function registered by AuthContext
let tokenResolver: (() => string | null | Promise<string | null>) | null = null;

/**
 * Registers an authentication token resolver (e.g. from Supabase auth session).
 */
export function setAuthTokenResolver(
  resolver: () => string | null | Promise<string | null>
): void {
  tokenResolver = resolver;
}

/**
 * Clears the registered token resolver on logout.
 */
export function clearAuthTokenResolver(): void {
  tokenResolver = null;
}

/**
 * Reusable Axios client configured for ResearchIQ backend API.
 */
export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor: dynamic token attachment without manual storage tampering
apiClient.interceptors.request.use(
  async (config: InternalAxiosRequestConfig) => {
    let token: string | null = null;

    if (tokenResolver) {
      try {
        token = await tokenResolver();
      } catch {
        token = null;
      }
    }

    if (token && config.headers) {
      if (typeof (config.headers as any).set === 'function') {
        (config.headers as any).set('Authorization', `Bearer ${token}`);
      } else {
        config.headers.Authorization = `Bearer ${token}`;
      }
    }

    // When payload is FormData, remove Content-Type so browser sets boundary multipart/form-data
    if (config.data instanceof FormData && config.headers) {
      delete config.headers['Content-Type'];
    }

    return config;
  },
  (error: AxiosError) => Promise.reject(error)
);

// Response interceptor: centralized error formatting
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    let errorMessage = 'An unexpected error occurred';
    let statusCode: number | undefined;
    let rawDetails: unknown;

    if (error.response) {
      statusCode = error.response.status;
      const data = error.response.data as Record<string, unknown> | undefined;

      if (data) {
        rawDetails = data;
        if (typeof data.detail === 'string') {
          errorMessage = data.detail;
        } else if (Array.isArray(data.detail)) {
          errorMessage = data.detail
            .map((item: { msg?: string }) => item.msg || JSON.stringify(item))
            .join('; ');
        } else if (typeof data.message === 'string') {
          errorMessage = data.message;
        }
      }
    } else if (error.request) {
      errorMessage = 'Network error: No response received from ResearchIQ API server';
    } else {
      errorMessage = error.message;
    }

    return Promise.reject(new ApiError(errorMessage, statusCode, rawDetails));
  }
);
