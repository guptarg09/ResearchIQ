import { apiClient } from '../../lib/api-client';
import type {
  ConversationDetail,
  ConversationSummary,
  RagQueryRequest,
  RagQueryResponse,
} from '../../types';

export const ragApi = {
  queryProject: async (projectId: number, request: RagQueryRequest): Promise<RagQueryResponse> => {
    const response = await apiClient.post<RagQueryResponse>(
      `/projects/${projectId}/rag/query`,
      request
    );
    return response.data;
  },

  listConversations: async (projectId: number): Promise<ConversationSummary[]> => {
    const response = await apiClient.get<ConversationSummary[]>(
      `/projects/${projectId}/conversations`
    );
    return response.data;
  },

  createConversation: async (projectId: number, title: string): Promise<ConversationSummary> => {
    const response = await apiClient.post<ConversationSummary>(
      `/projects/${projectId}/conversations`,
      { title }
    );
    return response.data;
  },

  getConversation: async (conversationId: number): Promise<ConversationDetail> => {
    const response = await apiClient.get<ConversationDetail>(
      `/conversations/${conversationId}`
    );
    return response.data;
  },

  deleteConversation: async (conversationId: number): Promise<void> => {
    await apiClient.delete(`/conversations/${conversationId}`);
  },
};
