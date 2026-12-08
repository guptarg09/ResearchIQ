import { apiClient } from '../../lib/api-client';
import type {
  DocumentDetail,
  DocumentItem,
  DocumentNotes,
  DocumentSummary,
} from '../../types';

export const documentsApi = {
  uploadDocument: async (projectId: number, file: File): Promise<DocumentItem> => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await apiClient.post<DocumentItem>(
      `/projects/${projectId}/documents/upload`,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );
    return response.data;
  },

  getDocuments: async (projectId: number, skip = 0, limit = 100): Promise<DocumentItem[]> => {
    const response = await apiClient.get<DocumentItem[]>(
      `/projects/${projectId}/documents/`,
      {
        params: { skip, limit },
      }
    );
    return response.data;
  },

  getDocument: async (documentId: number): Promise<DocumentDetail> => {
    const response = await apiClient.get<DocumentDetail>(`/documents/${documentId}`);
    return response.data;
  },

  getDocumentSummary: async (documentId: number): Promise<DocumentSummary> => {
    const response = await apiClient.get<DocumentSummary>(`/documents/${documentId}/summary`);
    return response.data;
  },

  getDocumentNotes: async (documentId: number): Promise<DocumentNotes> => {
    const response = await apiClient.get<DocumentNotes>(`/documents/${documentId}/notes`);
    return response.data;
  },

  retryProcessing: async (documentId: number): Promise<DocumentItem> => {
    const response = await apiClient.post<DocumentItem>(`/documents/${documentId}/retry`);
    return response.data;
  },

  deleteDocument: async (documentId: number): Promise<void> => {
    await apiClient.delete(`/documents/${documentId}`);
  },

  downloadDocument: async (documentId: number, filename: string): Promise<void> => {
    const response = await apiClient.get<Blob>(`/documents/${documentId}/download`, {
      responseType: 'blob',
    });
    const blobUrl = window.URL.createObjectURL(response.data);
    try {
      const link = document.createElement('a');
      link.href = blobUrl;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } finally {
      window.URL.revokeObjectURL(blobUrl);
    }
  },
};

