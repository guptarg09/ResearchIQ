import React, { useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { useProjects, useDeleteProject } from '../../features/projects/hooks';
import { useProjectDocuments, useDeleteDocument } from '../../features/documents/hooks';
import { CreateProjectModal } from '../../features/projects/components/CreateProjectModal';
import { EditProjectModal } from '../../features/projects/components/EditProjectModal';
import { UploadDocumentModal } from '../../features/documents/UploadDocumentModal';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import {
  Folder,
  FolderPlus,
  Edit3,
  Trash2,
  UploadCloud,
  Search,
  FileText,
  Clock,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  ArrowLeft,
  Calendar,
  Layers,
} from 'lucide-react';
import type { Project } from '../../types';

// Helper component to render live document count for a project card
const ProjectDocumentCount: React.FC<{ projectId: number }> = ({ projectId }) => {
  const { data: documents } = useProjectDocuments(projectId);
  const count = documents?.length ?? 0;
  return (
    <span className="text-xs text-slate-500 font-medium">
      {count} {count === 1 ? 'document' : 'documents'}
    </span>
  );
};

export const ProjectsPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedParamId = searchParams.get('id');

  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [editingProject, setEditingProject] = useState<Project | null>(null);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);

  const { data: projects, isLoading, isError, error, refetch } = useProjects();
  const deleteProjectMutation = useDeleteProject();
  const deleteDocMutation = useDeleteDocument();

  // Find active project if URL param ?id=... is present
  const activeProject = selectedParamId
    ? (projects || []).find((p) => p.id === parseInt(selectedParamId, 10)) || null
    : null;

  const { data: activeDocuments, isLoading: isLoadingDocs, refetch: refetchDocs } = useProjectDocuments(
    activeProject?.id
  );

  const handleOpenProject = (projectId: number) => {
    setSearchParams({ id: projectId.toString() });
  };

  const handleCloseProjectDetail = () => {
    setSearchParams({});
  };

  const handleDeleteProject = async (e: React.MouseEvent, project: Project) => {
    e.stopPropagation();
    if (
      window.confirm(
        `Are you sure you want to delete "${project.name}"? All associated documents, embeddings, and notes will be permanently removed.`
      )
    ) {
      await deleteProjectMutation.mutateAsync(project.id);
      if (activeProject?.id === project.id) {
        handleCloseProjectDetail();
      }
    }
  };

  const handleDeleteDoc = async (e: React.MouseEvent, docId: number) => {
    e.stopPropagation();
    if (window.confirm('Delete this document and all its chunks?')) {
      await deleteDocMutation.mutateAsync({
        documentId: docId,
        projectId: activeProject?.id,
      });
      refetchDocs();
    }
  };

  if (isLoading) {
    return (
      <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6 animate-pulse">
        <div className="h-8 w-48 bg-slate-200 rounded-lg" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-44 bg-slate-100 rounded-2xl" />
          ))}
        </div>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-4">
        <Card className="p-8 text-center border-red-200 bg-red-50/50 space-y-3">
          <AlertTriangle className="w-10 h-10 text-red-500 mx-auto" />
          <h2 className="text-lg font-bold text-slate-800">Failed to load projects</h2>
          <p className="text-sm text-slate-600 max-w-md mx-auto">
            {error instanceof Error ? error.message : 'Could not retrieve your projects.'}
          </p>
          <Button variant="primary" onClick={() => refetch()} className="mx-auto">
            Retry
          </Button>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6">
      {/* View Mode A: Active Project Detail */}
      {activeProject ? (
        <div className="space-y-6 animate-in fade-in duration-150">
          {/* Back button & Project Header */}
          <div className="space-y-4">
            <Button
              variant="ghost"
              size="sm"
              onClick={handleCloseProjectDetail}
              className="gap-2 text-slate-500 hover:text-slate-800 self-start -ml-2"
            >
              <ArrowLeft className="w-4 h-4" /> Back to All Projects
            </Button>

            <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div className="space-y-1.5 max-w-2xl">
                <div className="flex items-center gap-2">
                  <div className="w-9 h-9 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center">
                    <Folder className="w-5 h-5" />
                  </div>
                  <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
                    {activeProject.name}
                  </h1>
                </div>
                <p className="text-sm text-slate-500 leading-relaxed">
                  {activeProject.description || 'No description provided for this project.'}
                </p>
                <div className="flex items-center gap-4 text-xs text-slate-400 pt-1">
                  <span className="flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5" />
                    Created{' '}
                    {new Date(activeProject.created_at).toLocaleDateString(undefined, {
                      month: 'short',
                      day: 'numeric',
                      year: 'numeric',
                    })}
                  </span>
                  <span>•</span>
                  <ProjectDocumentCount projectId={activeProject.id} />
                </div>
              </div>

              {/* Action Buttons */}
              <div className="flex items-center gap-2.5 flex-wrap">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setEditingProject(activeProject)}
                  className="gap-1.5 text-slate-700"
                >
                  <Edit3 className="w-3.5 h-3.5" /> Edit
                </Button>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => navigate(`/search?projectId=${activeProject.id}`)}
                  className="gap-1.5 text-indigo-700 border-indigo-200 bg-indigo-50/50 hover:bg-indigo-50"
                >
                  <Search className="w-3.5 h-3.5" /> Semantic Search
                </Button>

                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => setIsUploadModalOpen(true)}
                  className="gap-1.5"
                >
                  <UploadCloud className="w-3.5 h-3.5" /> Upload Document
                </Button>

                <Button
                  variant="ghost"
                  size="sm"
                  onClick={(e) => handleDeleteProject(e, activeProject)}
                  className="text-slate-400 hover:text-red-600 p-2"
                  title="Delete Project"
                >
                  <Trash2 className="w-4 h-4" />
                </Button>
              </div>
            </div>
          </div>

          {/* Project Documents Section */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                <Layers className="w-5 h-5 text-indigo-600" />
                <span>Documents in this Project</span>
              </h2>
            </div>

            {isLoadingDocs ? (
              <div className="space-y-3">
                {[1, 2].map((i) => (
                  <div key={i} className="h-16 bg-slate-100 rounded-xl animate-pulse" />
                ))}
              </div>
            ) : activeDocuments && activeDocuments.length > 0 ? (
              <div className="bg-white border border-slate-200/80 rounded-2xl overflow-hidden shadow-2xs">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50/75 border-b border-slate-100 text-xs font-semibold text-slate-500">
                    <tr>
                      <th className="py-3 px-6">Document Name</th>
                      <th className="py-3 px-4">Size & Type</th>
                      <th className="py-3 px-4">Status</th>
                      <th className="py-3 px-6 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {activeDocuments.map((doc) => {
                      const isProcessing = doc.status === 'pending' || doc.status === 'processing';
                      const isCompleted = doc.status === 'completed';
                      const isFailed = doc.status === 'failed';

                      return (
                        <tr
                          key={doc.id}
                          onClick={() => navigate(`/documents/${doc.id}`)}
                          className="hover:bg-slate-50 cursor-pointer transition-colors group"
                        >
                          <td className="py-3.5 px-6">
                            <div className="flex items-center gap-3">
                              <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center shrink-0">
                                <FileText className="w-4 h-4" />
                              </div>
                              <span className="font-semibold text-slate-900 group-hover:text-indigo-600 transition-colors">
                                {doc.filename}
                              </span>
                            </div>
                          </td>

                          <td className="py-3.5 px-4 text-xs text-slate-500">
                            {(doc.file_size / (1024 * 1024)).toFixed(2)} MB • {doc.file_type.replace('application/', '')}
                          </td>

                          <td className="py-3.5 px-4">
                            {isCompleted && (
                              <Badge variant="success" size="sm" className="gap-1">
                                <CheckCircle2 className="w-3 h-3" /> Ready
                              </Badge>
                            )}
                            {isProcessing && (
                              <Badge variant="warning" size="sm" className="gap-1 animate-pulse">
                                <Clock className="w-3 h-3 animate-spin" /> Analyzing
                              </Badge>
                            )}
                            {isFailed && (
                              <Badge variant="danger" size="sm" className="gap-1">
                                <AlertTriangle className="w-3 h-3" /> Error
                              </Badge>
                            )}
                          </td>

                          <td className="py-3.5 px-6 text-right" onClick={(e) => e.stopPropagation()}>
                            <button
                              onClick={(e) => handleDeleteDoc(e, doc.id)}
                              className="p-1.5 text-slate-400 hover:text-red-600 rounded-md hover:bg-red-50 transition-colors"
                              title="Delete document"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <Card className="p-8 text-center border-dashed border-2 border-slate-200 bg-slate-50/50 space-y-3">
                <FileText className="w-8 h-8 text-slate-300 mx-auto" />
                <div>
                  <h3 className="text-sm font-bold text-slate-800">No documents in this project</h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Upload PDFs or research papers to begin semantic analysis.
                  </p>
                </div>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => setIsUploadModalOpen(true)}
                  className="gap-1.5 mx-auto"
                >
                  <UploadCloud className="w-3.5 h-3.5" /> Upload Document
                </Button>
              </Card>
            )}
          </div>
        </div>
      ) : (
        /* View Mode B: All Projects Grid */
        <div className="space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-900">Research Projects</h1>
              <p className="text-sm text-slate-500">
                Organize literature collections, track documents, and execute vector searches.
              </p>
            </div>

            <Button
              variant="primary"
              onClick={() => setIsCreateModalOpen(true)}
              className="gap-2 self-start sm:self-auto"
            >
              <FolderPlus className="w-4 h-4" />
              <span>New Project</span>
            </Button>
          </div>

          {projects && projects.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {projects.map((project) => (
                <div
                  key={project.id}
                  onClick={() => handleOpenProject(project.id)}
                  className="group bg-white border border-slate-200/80 hover:border-indigo-400 p-5 rounded-2xl shadow-2xs hover:shadow-md transition-all cursor-pointer flex flex-col justify-between"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center group-hover:scale-105 transition-transform">
                        <Folder className="w-5 h-5" />
                      </div>

                      <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                        <button
                          onClick={() => setEditingProject(project)}
                          className="p-1.5 text-slate-400 hover:text-slate-700 rounded-lg hover:bg-slate-100 transition-colors"
                          title="Edit project"
                        >
                          <Edit3 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={(e) => handleDeleteProject(e, project)}
                          className="p-1.5 text-slate-400 hover:text-red-600 rounded-lg hover:bg-red-50 transition-colors"
                          title="Delete project"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>

                    <div>
                      <h3 className="font-bold text-base text-slate-900 group-hover:text-indigo-600 transition-colors truncate">
                        {project.name}
                      </h3>
                      <p className="text-xs text-slate-500 mt-1 line-clamp-2 leading-relaxed">
                        {project.description || 'No description provided.'}
                      </p>
                    </div>
                  </div>

                  <div className="pt-4 mt-4 border-t border-slate-100 flex items-center justify-between">
                    <ProjectDocumentCount projectId={project.id} />
                    <span className="flex items-center gap-1 text-xs font-semibold text-indigo-600 group-hover:translate-x-0.5 transition-transform">
                      Open <ArrowRight className="w-3.5 h-3.5" />
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <Card className="p-12 text-center border-dashed border-2 border-slate-200 bg-slate-50/50 space-y-4">
              <div className="w-12 h-12 rounded-2xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto">
                <FolderPlus className="w-6 h-6" />
              </div>
              <div className="space-y-1">
                <h3 className="text-base font-bold text-slate-800">No projects yet</h3>
                <p className="text-xs text-slate-500 max-w-sm mx-auto">
                  Create your first research project to organize your papers, notes, and semantic search queries.
                </p>
              </div>
              <Button
                variant="primary"
                onClick={() => setIsCreateModalOpen(true)}
                className="gap-2 mx-auto"
              >
                <FolderPlus className="w-4 h-4" />
                <span>Create Your First Project</span>
              </Button>
            </Card>
          )}
        </div>
      )}

      {/* Modals */}
      <CreateProjectModal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        onCreated={(id) => handleOpenProject(id)}
      />

      <EditProjectModal
        isOpen={!!editingProject}
        onClose={() => setEditingProject(null)}
        project={editingProject}
      />

      {activeProject && (
        <UploadDocumentModal
          isOpen={isUploadModalOpen}
          onClose={() => setIsUploadModalOpen(false)}
          defaultProjectId={activeProject.id}
          onUploaded={() => refetchDocs()}
        />
      )}
    </div>
  );
};

