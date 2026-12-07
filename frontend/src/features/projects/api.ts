import { apiClient } from '../../lib/api-client';
import type { Project } from '../../types';

export interface CreateProjectInput {
  name: string;
  description?: string;
}

export interface UpdateProjectInput {
  name?: string;
  description?: string;
}

export const projectsApi = {
  getProjects: async (skip = 0, limit = 100): Promise<Project[]> => {
    const response = await apiClient.get<Project[]>('/projects/', {
      params: { skip, limit },
    });
    return response.data;
  },

  getProject: async (projectId: number): Promise<Project> => {
    const response = await apiClient.get<Project>(`/projects/${projectId}`);
    return response.data;
  },

  createProject: async (input: CreateProjectInput): Promise<Project> => {
    const response = await apiClient.post<Project>('/projects/', input);
    return response.data;
  },

  updateProject: async (projectId: number, input: UpdateProjectInput): Promise<Project> => {
    const response = await apiClient.patch<Project>(`/projects/${projectId}`, input);
    return response.data;
  },

  deleteProject: async (projectId: number): Promise<void> => {
    await apiClient.delete(`/projects/${projectId}`);
  },
};

