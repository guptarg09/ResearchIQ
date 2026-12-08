import React, { useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  FileText,
  Folder,
  MessageSquare,
  Plus,
  Send,
  ShieldAlert,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { useProjects } from '../../features/projects/hooks';
import {
  useConversationDetail,
  useDeleteConversation,
  useProjectConversations,
  useRagQuery,
} from '../../features/rag/hooks';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';

const SUGGESTED_PROMPTS = [
  'What are the core methodologies proposed across the papers in this project?',
  'Summarize key empirical findings and experimental metrics with citations.',
  'What limitations or open problems are highlighted in the retrieved literature?',
];

export const AIResearchPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const projectParam = searchParams.get('projectId');
  const conversationParam = searchParams.get('conversationId');

  const { data: projects, isLoading: isLoadingProjects } = useProjects();
  const [userSelectedProjectId, setUserSelectedProjectId] = useState<number | null>(null);
  const [selectedConversationId, setSelectedConversationId] = useState<number | null>(
    conversationParam ? parseInt(conversationParam, 10) : null
  );
  const [prompt, setPrompt] = useState('');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const parsedProjectParam = projectParam ? parseInt(projectParam, 10) : null;
  const activeProjectId =
    userSelectedProjectId ??
    (parsedProjectParam && !Number.isNaN(parsedProjectParam) ? parsedProjectParam : null) ??
    (projects && projects.length > 0 ? projects[0].id : null);

  const {
    data: conversations,
    isLoading: isLoadingConversations,
  } = useProjectConversations(activeProjectId);

  const {
    data: conversationDetail,
    isLoading: isLoadingDetail,
  } = useConversationDetail(selectedConversationId);

  const ragMutation = useRagQuery();
  const deleteMutation = useDeleteConversation();

  const messages = conversationDetail?.messages ?? [];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length, ragMutation.isPending]);

  const handleSelectProject = (newProjectId: number) => {
    setUserSelectedProjectId(newProjectId);
    setSelectedConversationId(null);
    setErrorMessage(null);
    setSearchParams({ projectId: String(newProjectId) });
  };

  const handleSelectConversation = (conversationId: number | null) => {
    setSelectedConversationId(conversationId);
    setErrorMessage(null);
    if (activeProjectId !== null) {
      if (conversationId !== null) {
        setSearchParams({
          projectId: String(activeProjectId),
          conversationId: String(conversationId),
        });
      } else {
        setSearchParams({ projectId: String(activeProjectId) });
      }
    }
  };

  const handleDeleteConversation = async (conversationId: number) => {
    if (activeProjectId === null) return;
    try {
      setErrorMessage(null);
      await deleteMutation.mutateAsync({ conversationId, projectId: activeProjectId });
      if (selectedConversationId === conversationId) {
        handleSelectConversation(null);
      }
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : 'Failed to delete conversation.');
    }
  };

  const handleSubmit = async (e?: React.FormEvent, overridePrompt?: string) => {
    if (e) e.preventDefault();
    const activePrompt = (overridePrompt ?? prompt).trim();
    if (!activePrompt) {
      setErrorMessage('Please enter a research question.');
      return;
    }
    if (activeProjectId === null) {
      setErrorMessage('Please create or select a project first.');
      return;
    }

    try {
      setErrorMessage(null);
      const response = await ragMutation.mutateAsync({
        projectId: activeProjectId,
        request: {
          query: activePrompt,
          conversation_id: selectedConversationId,
          top_k: 6,
        },
      });
      setPrompt('');
      handleSelectConversation(response.conversation_id);
    } catch (err: unknown) {
      setErrorMessage(
        err instanceof Error ? err.message : 'Failed to synthesize answer. Please try again.'
      );
    }
  };

  const hasProjects = !isLoadingProjects && projects && projects.length > 0;

  return (
    <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 flex items-center gap-2">
              <Sparkles className="w-6 h-6 text-indigo-600" />
              <span>AI Research Assistant</span>
            </h1>
            <Badge variant="accent" size="sm">
              Citation-Grounded RAG
            </Badge>
          </div>
          <p className="text-sm text-slate-500">
            Ask multi-turn research questions grounded strictly in your uploaded project papers.
          </p>
        </div>

        {/* Project Workspace Selector */}
        {hasProjects && (
          <div className="flex items-center gap-2 shrink-0">
            <Folder className="w-4 h-4 text-slate-400" />
            <label htmlFor="rag-project-select" className="sr-only">
              Select Research Project
            </label>
            <select
              id="rag-project-select"
              value={activeProjectId ?? ''}
              onChange={(e) => handleSelectProject(Number(e.target.value))}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-800 shadow-xs focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            >
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* Empty Projects State */}
      {!isLoadingProjects && (!projects || projects.length === 0) && (
        <Card className="p-8 text-center space-y-3 border-slate-200">
          <BookOpen className="w-8 h-8 text-indigo-500 mx-auto" />
          <h2 className="text-lg font-semibold text-slate-900">No Research Projects Found</h2>
          <p className="text-sm text-slate-500 max-w-md mx-auto">
            Create a project and upload PDF or Markdown papers first so ResearchIQ can retrieve passages and cite pages.
          </p>
          <div className="pt-2">
            <Button onClick={() => navigate('/projects')}>Go to Projects</Button>
          </div>
        </Card>
      )}

      {/* Main Split Workspace */}
      {hasProjects && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          {/* Conversation Threads Sidebar */}
          <Card className="lg:col-span-4 xl:col-span-3 p-4 space-y-4 border-slate-200">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Conversations
              </h2>
              <Button
                size="sm"
                variant="secondary"
                onClick={() => handleSelectConversation(null)}
                className="gap-1"
              >
                <Plus className="w-3.5 h-3.5" />
                New Chat
              </Button>
            </div>

            <div className="space-y-1.5 max-h-[480px] overflow-y-auto pr-1">
              {isLoadingConversations ? (
                <p className="text-xs text-slate-400 py-4 text-center">Loading threads...</p>
              ) : conversations && conversations.length > 0 ? (
                conversations.map((conv) => {
                  const isActive = conv.id === selectedConversationId;
                  return (
                    <div
                      key={conv.id}
                      className={`group flex items-center justify-between gap-2 rounded-lg px-3 py-2 text-sm transition-colors ${
                        isActive
                          ? 'bg-indigo-50 text-indigo-900 border border-indigo-200'
                          : 'text-slate-700 hover:bg-slate-50 border border-transparent'
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => handleSelectConversation(conv.id)}
                        className="flex-1 text-left min-w-0"
                      >
                        <div className="flex items-center gap-2">
                          <MessageSquare className="w-3.5 h-3.5 shrink-0 text-slate-400" />
                          <span className="truncate font-medium">{conv.title}</span>
                        </div>
                        <span className="block text-[11px] text-slate-400 pl-5">
                          {conv.message_count} {conv.message_count === 1 ? 'message' : 'messages'}
                        </span>
                      </button>

                      <button
                        type="button"
                        onClick={() => handleDeleteConversation(conv.id)}
                        disabled={deleteMutation.isPending}
                        title="Delete conversation"
                        className="p-1 text-slate-400 hover:text-rose-600 opacity-70 group-hover:opacity-100 transition-opacity shrink-0"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  );
                })
              ) : (
                <p className="text-xs text-slate-400 py-6 text-center">
                  No conversations yet in this project. Ask your first question to start a thread.
                </p>
              )}
            </div>
          </Card>

          {/* Active Conversation Pane */}
          <Card className="lg:col-span-8 xl:col-span-9 flex flex-col min-h-[540px] border-slate-200 overflow-hidden">
            {/* Messages Feed */}
            <div className="flex-1 p-5 space-y-5 overflow-y-auto max-h-[560px] bg-slate-50/40">
              {selectedConversationId !== null && isLoadingDetail ? (
                <p className="text-sm text-slate-400 text-center py-12">
                  Loading conversation history...
                </p>
              ) : messages.length === 0 ? (
                <div className="py-10 px-4 text-center space-y-5 max-w-xl mx-auto">
                  <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-indigo-50 text-indigo-600">
                    <Sparkles className="w-6 h-6" />
                  </div>
                  <div className="space-y-1.5">
                    <h2 className="text-lg font-semibold text-slate-900">
                      Ask across your project literature
                    </h2>
                    <p className="text-sm text-slate-500">
                      Every answer is synthesized from semantically retrieved chunks and linked to verifiable document pages.
                    </p>
                  </div>
                  <div className="grid grid-cols-1 gap-2 text-left">
                    {SUGGESTED_PROMPTS.map((suggestion) => (
                      <button
                        key={suggestion}
                        type="button"
                        onClick={() => handleSubmit(undefined, suggestion)}
                        disabled={ragMutation.isPending}
                        className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-xs sm:text-sm text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/40 transition-colors"
                      >
                        {suggestion}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                messages.map((message) => {
                  const isUser = message.role === 'user';
                  const hasCitations = message.citations && message.citations.length > 0;
                  return (
                    <div
                      key={message.id}
                      className={`flex flex-col ${isUser ? 'items-end' : 'items-start'}`}
                    >
                      <div
                        className={`max-w-[88%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                          isUser
                            ? 'bg-navy-950 text-white'
                            : 'bg-white border border-slate-200 text-slate-800 shadow-xs'
                        }`}
                      >
                        {!isUser && (
                          <div className="flex items-center gap-2 mb-2 pb-1.5 border-b border-slate-100">
                            {hasCitations ? (
                              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700">
                                <CheckCircle2 className="w-3.5 h-3.5" />
                                Grounded in {message.citations.length}{' '}
                                {message.citations.length === 1 ? 'source' : 'sources'}
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-700">
                                <ShieldAlert className="w-3.5 h-3.5" />
                                Insufficient project evidence
                              </span>
                            )}
                          </div>
                        )}

                        <div>{message.content}</div>

                        {!isUser && hasCitations && (
                          <div className="mt-3 pt-2.5 border-t border-slate-100 space-y-2">
                            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                              Verified Citations
                            </p>
                            <div className="flex flex-wrap gap-1.5">
                              {message.citations.map((citation) => (
                                <button
                                  key={`${message.id}-${citation.chunk_id}`}
                                  type="button"
                                  title={citation.excerpt || citation.document_filename}
                                  onClick={() =>
                                    navigate(
                                      `/projects/${activeProjectId}/documents/${citation.document_id}`
                                    )
                                  }
                                  className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50/70 px-2.5 py-1 text-xs font-medium text-indigo-800 hover:bg-indigo-100 transition-colors"
                                >
                                  <FileText className="w-3 h-3 shrink-0" />
                                  <span className="truncate max-w-[180px]">
                                    {citation.document_filename}
                                  </span>
                                  {citation.page_number ? (
                                    <span className="text-indigo-600 font-semibold">
                                      p. {citation.page_number}
                                    </span>
                                  ) : (
                                    <span className="text-indigo-500">
                                      chunk #{citation.chunk_index + 1}
                                    </span>
                                  )}
                                </button>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })
              )}

              {ragMutation.isPending && (
                <div className="flex justify-start">
                  <div className="rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-500 shadow-xs">
                    Retrieving chunks and verifying citations...
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* Error Banner */}
            {errorMessage && (
              <div className="mx-5 mt-3 flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs text-rose-700">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{errorMessage}</span>
              </div>
            )}

            {/* Prompt Input Bar */}
            <form
              onSubmit={(e) => handleSubmit(e)}
              className="p-4 bg-white border-t border-slate-200 flex items-end gap-3"
            >
              <div className="flex-1">
                <label htmlFor="rag-query-input" className="sr-only">
                  Ask a research question
                </label>
                <textarea
                  id="rag-query-input"
                  rows={2}
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      handleSubmit();
                    }
                  }}
                  placeholder="Ask a question grounded in this project's papers..."
                  className="w-full resize-none rounded-xl border border-slate-300 bg-slate-50/50 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>
              <Button
                type="submit"
                disabled={ragMutation.isPending || !prompt.trim()}
                className="shrink-0 gap-1.5"
              >
                <Send className="w-4 h-4" />
                Ask
              </Button>
            </form>
          </Card>
        </div>
      )}
    </div>
  );
};
