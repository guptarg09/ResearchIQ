import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { documentsApi } from './api';
import type { DocumentDetail, DocumentItem } from '../../types';

export function useProjectDocuments(projectId: number | null | undefined) {
  return useQuery({
    queryKey: ['projects', projectId, 'documents'],
    queryFn: () => {
      if (!projectId) return [];
      return documentsApi.getDocuments(projectId);
    },
    enabled: !!projectId,
    refetchInterval: (query) => {
      const data = query.state.data as DocumentItem[] | undefined;
      const hasUnfinished = data?.some(
        (doc) => doc.status === 'pending' || doc.status === 'processing'
      );
      return hasUnfinished ? 2500 : false;
    },
  });
}

export function useDocument(documentId: number | null | undefined) {
  return useQuery({
    queryKey: ['documents', documentId],
    queryFn: () => {
      if (!documentId) throw new Error('Document ID is required');
      return documentsApi.getDocument(documentId);
    },
    enabled: !!documentId,
    refetchInterval: (query) => {
      const data = query.state.data as DocumentDetail | undefined;
      if (!data) return false;
      return data.status === 'pending' || data.status === 'processing' ? 2000 : false;
    },
  });
}

export function useDocumentSummary(documentId: number | null | undefined, enabled = true) {
  return useQuery({
    queryKey: ['documents', documentId, 'summary'],
    queryFn: () => {
      if (!documentId) throw new Error('Document ID is required');
      return documentsApi.getDocumentSummary(documentId);
    },
    enabled: !!documentId && enabled,
    retry: 1,
  });
}

export function useDocumentNotes(documentId: number | null | undefined, enabled = true) {
  return useQuery({
    queryKey: ['documents', documentId, 'notes'],
    queryFn: () => {
      if (!documentId) throw new Error('Document ID is required');
      return documentsApi.getDocumentNotes(documentId);
    },
    enabled: !!documentId && enabled,
    retry: 1,
  });
}

export function useUploadDocument() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ projectId, file }: { projectId: number; file: File }) =>
      documentsApi.uploadDocument(projectId, file),
    onSuccess: (newDoc, variables) => {
      queryClient.invalidateQueries({
        queryKey: ['projects', variables.projectId, 'documents'],
      });
      queryClient.setQueryData(['documents', newDoc.id], newDoc);
    },
  });
}

export function useRetryDocumentProcessing() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (documentId: number) => documentsApi.retryProcessing(documentId),
    onSuccess: (updatedDoc) => {
      queryClient.invalidateQueries({ queryKey: ['documents', updatedDoc.id] });
      queryClient.invalidateQueries({
        queryKey: ['projects', updatedDoc.project_id, 'documents'],
      });
    },
  });
}

export function useDeleteDocument() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ documentId }: { documentId: number; projectId?: number }) =>
      documentsApi.deleteDocument(documentId),
    onSuccess: (_, variables) => {
      if (variables.projectId) {
        queryClient.invalidateQueries({
          queryKey: ['projects', variables.projectId, 'documents'],
        });
      }
      queryClient.removeQueries({ queryKey: ['documents', variables.documentId] });
    },
  });
}

