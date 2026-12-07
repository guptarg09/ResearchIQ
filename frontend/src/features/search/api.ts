import { apiClient } from '../../lib/api-client';
import type { SearchRequest, SearchResponse } from '../../types';

export const searchApi = {
  searchProject: async (projectId: number, request: SearchRequest): Promise<SearchResponse> => {
    const response = await apiClient.post<SearchResponse>(
      `/projects/${projectId}/search`,
      request
    );
    return response.data;
  },
};

