import { useMutation } from '@tanstack/react-query';
import { searchApi } from './api';
import type { SearchRequest } from '../../types';

export function useProjectSearch() {
  return useMutation({
    mutationFn: ({ projectId, request }: { projectId: number; request: SearchRequest }) =>
      searchApi.searchProject(projectId, request),
  });
}

