import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CreateProjectInput, UpdateProjectInput, projectsApi } from './api';

export function useProjects(skip = 0, limit = 100) {
  return useQuery({
    queryKey: ['projects', skip, limit],
    queryFn: () => projectsApi.getProjects(skip, limit),
  });
}

export function useProject(projectId: number | null | undefined) {
  return useQuery({
    queryKey: ['projects', projectId],
    queryFn: () => {
      if (!projectId) throw new Error('Project ID is required');
      return projectsApi.getProject(projectId);
    },
    enabled: !!projectId,
  });
}

export function useCreateProject() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (input: CreateProjectInput) => projectsApi.createProject(input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] });
    },
  });
}

export function useUpdateProject() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ projectId, input }: { projectId: number; input: UpdateProjectInput }) =>
      projectsApi.updateProject(projectId, input),
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: ['projects'] });
      queryClient.setQueryData(['projects', updated.id], updated);
    },
  });
}

export function useDeleteProject() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (projectId: number) => projectsApi.deleteProject(projectId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] });
    },
  });
}

