import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useProjects } from '../../features/projects/hooks';
import { useProjectDocuments, useDeleteDocument, useRetryDocumentProcessing } from '../../features/documents/hooks';
import { UploadDocumentModal } from '../../features/documents/UploadDocumentModal';
import { CreateProjectModal } from '../../features/projects/components/CreateProjectModal';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import {
  FileText,
  UploadCloud,
  FolderPlus,
  Search,
  Sparkles,
  BookOpen,
  Clock,
  CheckCircle2,
  AlertTriangle,
  Trash2,
  RefreshCw,
  Folder,
} from 'lucide-react';

export const DocumentsPage: React.FC = () => {
  const navigate = useNavigate();
  const [userSelectedProjectId, setUserSelectedProjectId] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [isCreateProjectOpen, setIsCreateProjectOpen] = useState(false);

  const { data: projects, isLoading: isLoadingProjects } = useProjects();

  // Derived active project id
  const activeProjectId =
    userSelectedProjectId ?? (projects && projects.length > 0 ? projects[0].id : null);

  const {
    data: documents,
    isLoading: isLoadingDocuments,
    refetch,
  } = useProjectDocuments(activeProjectId);

  const deleteMutation = useDeleteDocument();
  const retryMutation = useRetryDocumentProcessing();

  const filteredDocuments = (documents || []).filter((doc) =>
    doc.filename.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleDelete = async (e: React.MouseEvent, docId: number) => {
    e.stopPropagation();
    if (window.confirm('Are you sure you want to delete this document? All vectors and notes will be removed.')) {
      await deleteMutation.mutateAsync({
        documentId: docId,
        projectId: activeProjectId || undefined,
      });
      refetch();
    }
  };

  const handleRetry = async (e: React.MouseEvent, docId: number) => {
    e.stopPropagation();
    await retryMutation.mutateAsync(docId);
    refetch();
  };

  return (
    <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Research Literature & Documents</h1>
          <p className="text-sm text-slate-500">
            Upload PDFs and research papers to generate AI executive summaries and short notes.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            onClick={() => setIsCreateProjectOpen(true)}
            className="gap-2 text-slate-700"
          >
            <FolderPlus className="w-4 h-4 text-indigo-600" />
            <span>New Project</span>
          </Button>

          <Button
            variant="primary"
            onClick={() => setIsUploadModalOpen(true)}
            className="gap-2"
          >
            <UploadCloud className="w-4 h-4" />
            <span>Upload Document</span>
          </Button>
        </div>
      </div>

      {/* Project Selector & Search Toolbar */}
      <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-4 bg-white p-4 rounded-2xl border border-slate-200/80 shadow-2xs">
        <div className="flex items-center gap-3 flex-wrap">
          <span className="text-xs font-semibold text-slate-500 flex items-center gap-1.5 uppercase tracking-wider">
            <Folder className="w-3.5 h-3.5" /> Project:
          </span>
          {isLoadingProjects ? (
            <div className="h-9 w-40 bg-slate-100 rounded-lg animate-pulse" />
          ) : projects && projects.length > 0 ? (
            <select
              value={activeProjectId || ''}
              onChange={(e) => setUserSelectedProjectId(Number(e.target.value))}
              className="px-3 py-1.5 text-sm font-semibold bg-indigo-50/50 text-indigo-900 border border-indigo-200 rounded-xl focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20"
            >
              {projects.map((proj) => (
                <option key={proj.id} value={proj.id}>
                  {proj.name}
                </option>
              ))}
            </select>
          ) : (
            <span className="text-xs text-amber-700 bg-amber-50 px-2 py-1 rounded-md">
              No projects created yet
            </span>
          )}
        </div>

        <div className="relative w-full md:w-72">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search papers by filename..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 text-xs rounded-xl border border-slate-200 focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 bg-slate-50/50 text-slate-900 placeholder-slate-400"
          />
        </div>
      </div>

      {/* Documents Table / Card List */}
      {isLoadingDocuments ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-20 bg-slate-100 rounded-2xl animate-pulse" />
          ))}
        </div>
      ) : filteredDocuments.length > 0 ? (
        <div className="bg-white border border-slate-200/80 rounded-2xl overflow-hidden shadow-2xs">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50/75 border-b border-slate-100 text-xs font-semibold text-slate-500">
              <tr>
                <th className="py-3.5 px-6">Document</th>
                <th className="py-3.5 px-4 hidden md:table-cell">Format</th>
                <th className="py-3.5 px-4">AI Intelligence</th>
                <th className="py-3.5 px-4 hidden sm:table-cell">Status</th>
                <th className="py-3.5 px-6 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredDocuments.map((doc) => {
                const isProcessing = doc.status === 'pending' || doc.status === 'processing';
                const isCompleted = doc.status === 'completed';
                const isFailed = doc.status === 'failed';

                return (
                  <tr
                    key={doc.id}
                    onClick={() => navigate(`/documents/${doc.id}`)}
                    className="hover:bg-slate-50/80 cursor-pointer transition-colors group"
                  >
                    <td className="py-4 px-6">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center shrink-0 group-hover:bg-indigo-600 group-hover:text-white transition-colors">
                          <FileText className="w-4 h-4" />
                        </div>
                        <div className="min-w-0">
                          <p className="font-semibold text-slate-900 group-hover:text-indigo-600 transition-colors truncate max-w-sm md:max-w-md">
                            {doc.filename}
                          </p>
                          <p className="text-xs text-slate-400">
                            {(doc.file_size / (1024 * 1024)).toFixed(2)} MB • {doc.page_count ?? 1} pg
                          </p>
                        </div>
                      </div>
                    </td>

                    <td className="py-4 px-4 hidden md:table-cell">
                      <span className="text-xs font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-600 uppercase">
                        {doc.file_type.replace('application/', '').replace('text/', '')}
                      </span>
                    </td>

                    <td className="py-4 px-4">
                      <div className="flex items-center gap-1.5 flex-wrap">
                        {isCompleted && (
                          <>
                            <span className="inline-flex items-center gap-1 text-2xs font-semibold px-2 py-0.5 rounded-md bg-indigo-50 text-indigo-700 border border-indigo-100">
                              <Sparkles className="w-3 h-3" /> Summary
                            </span>
                            <span className="inline-flex items-center gap-1 text-2xs font-semibold px-2 py-0.5 rounded-md bg-emerald-50 text-emerald-700 border border-emerald-100">
                              <BookOpen className="w-3 h-3" /> Short Notes
                            </span>
                          </>
                        )}
                        {isProcessing && (
                          <span className="inline-flex items-center gap-1 text-2xs font-medium text-amber-700 bg-amber-50 px-2 py-0.5 rounded-md animate-pulse">
                            <Clock className="w-3 h-3 animate-spin" /> Analyzing...
                          </span>
                        )}
                        {isFailed && (
                          <span className="inline-flex items-center gap-1 text-2xs font-medium text-red-700 bg-red-50 px-2 py-0.5 rounded-md">
                            <AlertTriangle className="w-3 h-3" /> Failed
                          </span>
                        )}
                      </div>
                    </td>

                    <td className="py-4 px-4 hidden sm:table-cell">
                      {isCompleted && (
                        <span className="inline-flex items-center gap-1 text-xs text-emerald-600 font-medium">
                          <CheckCircle2 className="w-3.5 h-3.5" /> Ready
                        </span>
                      )}
                      {isProcessing && (
                        <span className="inline-flex items-center gap-1 text-xs text-amber-600 font-medium">
                          <Clock className="w-3.5 h-3.5" /> In progress
                        </span>
                      )}
                      {isFailed && (
                        <span className="inline-flex items-center gap-1 text-xs text-red-600 font-medium">
                          <AlertTriangle className="w-3.5 h-3.5" /> Error
                        </span>
                      )}
                    </td>

                    <td className="py-4 px-6 text-right">
                      <div className="flex items-center justify-end gap-2" onClick={(e) => e.stopPropagation()}>
                        {isFailed && (
                          <button
                            onClick={(e) => handleRetry(e, doc.id)}
                            className="p-1.5 text-slate-400 hover:text-amber-600 rounded-lg hover:bg-amber-50 transition-colors"
                            title="Retry Processing"
                          >
                            <RefreshCw className="w-4 h-4" />
                          </button>
                        )}
                        <button
                          onClick={(e) => handleDelete(e, doc.id)}
                          className="p-1.5 text-slate-400 hover:text-red-600 rounded-lg hover:bg-red-50 transition-colors"
                          title="Delete Document"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : (
        <Card className="p-12 text-center border-dashed border-2 border-slate-200 bg-slate-50/50 space-y-4">
          <div className="w-12 h-12 rounded-2xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto">
            <UploadCloud className="w-6 h-6" />
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-bold text-slate-800">No documents in this project</h3>
            <p className="text-xs text-slate-500 max-w-sm mx-auto">
              Upload your research PDFs, markdown files, or papers to extract insights, generate summaries, and take structured notes.
            </p>
          </div>
          <Button
            variant="primary"
            onClick={() => setIsUploadModalOpen(true)}
            className="gap-2 mx-auto"
          >
            <UploadCloud className="w-4 h-4" />
            <span>Upload Your First Document</span>
          </Button>
        </Card>
      )}

      {/* Modals */}
      <UploadDocumentModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        defaultProjectId={activeProjectId || undefined}
        onUploaded={() => refetch()}
      />

      <CreateProjectModal
        isOpen={isCreateProjectOpen}
        onClose={() => setIsCreateProjectOpen(false)}
        onCreated={(id) => setUserSelectedProjectId(id)}
      />
    </div>
  );
};
