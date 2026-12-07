import { QueryClient } from '@tanstack/react-query';
import type { ApiErrorDetail } from '../lib/api-client';

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 minutes
      gcTime: 10 * 60 * 1000,    // 10 minutes
      refetchOnWindowFocus: false,
      retry: (failureCount, error) => {
        const apiError = error as unknown as ApiErrorDetail;
        // Do not retry 4xx client errors (400, 401, 403, 404, 422)
        if (apiError?.statusCode && apiError.statusCode >= 400 && apiError.statusCode < 500) {
          return false;
        }
        return failureCount < 2;
      },
    },
    mutations: {
      retry: false,
    },
  },
});

