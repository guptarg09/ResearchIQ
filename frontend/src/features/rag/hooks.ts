import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ragApi } from './api';
import type { RagQueryRequest } from '../../types';

export function useProjectConversations(projectId: number | null) {
  return useQuery({
    queryKey: ['conversations', projectId],
    queryFn: () => ragApi.listConversations(projectId!),
    enabled: projectId !== null,
  });
}

export function useConversationDetail(conversationId: number | null) {
  return useQuery({
    queryKey: ['conversation', conversationId],
    queryFn: () => ragApi.getConversation(conversationId!),
    enabled: conversationId !== null,
  });
}

export function useRagQuery() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ projectId, request }: { projectId: number; request: RagQueryRequest }) =>
      ragApi.queryProject(projectId, request),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['conversations', data.project_id] });
      queryClient.invalidateQueries({ queryKey: ['conversation', data.conversation_id] });
    },
  });
}

export function useDeleteConversation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ conversationId }: { conversationId: number; projectId: number }) =>
      ragApi.deleteConversation(conversationId),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['conversations', variables.projectId] });
      queryClient.removeQueries({ queryKey: ['conversation', variables.conversationId] });
    },
  });
}
