import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/useAuth';
import { useProjects } from '../../features/projects/hooks';
import { CreateProjectModal } from '../../features/projects/components/CreateProjectModal';
import { UploadDocumentModal } from '../../features/documents/UploadDocumentModal';
import { Card } from '../ui/Card';
import {
  Folder,
  FolderPlus,
  FileText,
  Search,
  UploadCloud,
  ArrowRight,
  Plus,
} from 'lucide-react';

export const HomeShellView: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [isCreateProjectOpen, setIsCreateProjectOpen] = useState(false);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);

  const { data: projects = [], isLoading: isLoadingProjects } = useProjects();

  const userEmail = user?.email || 'Researcher';
  const rawFirstName =
    (user?.supabaseUser?.user_metadata?.first_name as string | undefined) ||
    (userEmail.includes('gupta')
      ? 'Ritesh'
      : userEmail.split('@')[0].replace(/[._-]/g, ' ').split(' ')[0]);
  const displayName = rawFirstName
    ? rawFirstName.charAt(0).toUpperCase() + rawFirstName.slice(1)
    : 'Researcher';

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto space-y-8">
      {/* Welcome Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <h1 className="text-2xl font-bold tracking-tight text-[#0F172A]">
            Welcome back, {displayName}
          </h1>
          <p className="text-sm text-[#64748B]">
            Manage your research projects, upload papers, and search indexed literature.
          </p>
        </div>

        <div className="flex items-center gap-2.5 shrink-0">
          <button
            onClick={() => setIsCreateProjectOpen(true)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold text-[#0F172A] bg-white border border-[#CBD5E1] rounded-[10px] hover:bg-[#F8FAFC] transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>New Project</span>
          </button>
          <button
            onClick={() => setIsUploadModalOpen(true)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold text-white bg-[#4F46E5] hover:bg-[#4338CA] rounded-[10px] transition-colors cursor-pointer"
          >
            <UploadCloud className="w-3.5 h-3.5" />
            <span>Upload Document</span>
          </button>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card
          onClick={() => navigate('/projects')}
          className="p-5 cursor-pointer hover:border-[#4F46E5]/50 transition-colors flex flex-col justify-between gap-4"
        >
          <div className="space-y-2">
            <div className="w-9 h-9 rounded-[10px] bg-[#EEF2FF] text-[#4F46E5] flex items-center justify-center">
              <Folder className="w-4 h-4" />
            </div>
            <h2 className="text-sm font-semibold text-[#0F172A]">Research Projects</h2>
            <p className="text-xs text-[#64748B] leading-relaxed">
              Organize literature collections and inspect uploaded project documents.
            </p>
          </div>
          <div className="flex items-center gap-1 text-xs font-semibold text-[#4F46E5]">
            <span>Open Projects</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </div>
        </Card>

        <Card
          onClick={() => navigate('/papers')}
          className="p-5 cursor-pointer hover:border-[#4F46E5]/50 transition-colors flex flex-col justify-between gap-4"
        >
          <div className="space-y-2">
            <div className="w-9 h-9 rounded-[10px] bg-[#EEF2FF] text-[#4F46E5] flex items-center justify-center">
              <FileText className="w-4 h-4" />
            </div>
            <h2 className="text-sm font-semibold text-[#0F172A]">Papers & Summaries</h2>
            <p className="text-xs text-[#64748B] leading-relaxed">
              Upload PDFs, Markdown, or text documents and review extracted insights.
            </p>
          </div>
          <div className="flex items-center gap-1 text-xs font-semibold text-[#4F46E5]">
            <span>Browse Papers</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </div>
        </Card>

        <Card
          onClick={() => navigate('/search')}
          className="p-5 cursor-pointer hover:border-[#4F46E5]/50 transition-colors flex flex-col justify-between gap-4"
        >
          <div className="space-y-2">
            <div className="w-9 h-9 rounded-[10px] bg-[#EEF2FF] text-[#4F46E5] flex items-center justify-center">
              <Search className="w-4 h-4" />
            </div>
            <h2 className="text-sm font-semibold text-[#0F172A]">Semantic Search</h2>
            <p className="text-xs text-[#64748B] leading-relaxed">
              Run natural-language queries across BGE-M3 vector embeddings in pgvector.
            </p>
          </div>
          <div className="flex items-center gap-1 text-xs font-semibold text-[#4F46E5]">
            <span>Search Literature</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </div>
        </Card>
      </div>

      {/* Projects Overview */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-[#0F172A]">Your Projects</h2>
          <NavLink
            to="/projects"
            className="text-xs font-semibold text-[#4F46E5] hover:text-[#4338CA] flex items-center gap-1"
          >
            <span>View all</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </NavLink>
        </div>

        {isLoadingProjects ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-28 rounded-[12px] bg-[#F1F5F9] animate-pulse" />
            ))}
          </div>
        ) : projects.length === 0 ? (
          <Card className="p-8 text-center border-dashed border-[#CBD5E1]">
            <div className="w-10 h-10 rounded-[10px] bg-[#EEF2FF] text-[#4F46E5] flex items-center justify-center mx-auto mb-3">
              <FolderPlus className="w-5 h-5" />
            </div>
            <h3 className="text-sm font-semibold text-[#0F172A]">No projects yet</h3>
            <p className="text-xs text-[#64748B] mt-1 max-w-sm mx-auto">
              Create your first project to organize documents and run semantic search.
            </p>
            <button
              onClick={() => setIsCreateProjectOpen(true)}
              className="mt-4 inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold text-white bg-[#4F46E5] hover:bg-[#4338CA] rounded-[10px] transition-colors cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Create Project</span>
            </button>
          </Card>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {projects.slice(0, 6).map((project) => (
              <Card
                key={project.id}
                onClick={() => navigate(`/projects?id=${project.id}`)}
                className="p-4 cursor-pointer hover:border-[#4F46E5]/50 transition-colors space-y-2"
              >
                <div className="flex items-center gap-2.5">
                  <div className="w-8 h-8 rounded-[8px] bg-[#EEF2FF] text-[#4F46E5] flex items-center justify-center shrink-0">
                    <Folder className="w-4 h-4" />
                  </div>
                  <h3 className="font-semibold text-sm text-[#0F172A] truncate">
                    {project.name}
                  </h3>
                </div>
                <p className="text-xs text-[#64748B] line-clamp-2">
                  {project.description || 'Research project workspace.'}
                </p>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Modals */}
      <CreateProjectModal
        isOpen={isCreateProjectOpen}
        onClose={() => setIsCreateProjectOpen(false)}
        onCreated={(id) => {
          setIsCreateProjectOpen(false);
          navigate(`/projects?id=${id}`);
        }}
      />

      <UploadDocumentModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onUploaded={(docId) => navigate(`/documents/${docId}`)}
      />
    </div>
  );
};
