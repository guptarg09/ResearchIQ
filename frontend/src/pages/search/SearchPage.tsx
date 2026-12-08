import React, { useState, useEffect, useRef } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { useProjects } from '../../features/projects/hooks';
import { useProjectSearch } from '../../features/search/hooks';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import {
  Search,
  Folder,
  FileText,
  Sparkles,
  ExternalLink,
  AlertCircle,
  HelpCircle,
  ArrowRight,
} from 'lucide-react';
import type { SearchResponse } from '../../types';

export const SearchPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const projectParam = searchParams.get('projectId');
  const queryParam = searchParams.get('q');

  const { data: projects, isLoading: isLoadingProjects } = useProjects();
  const [userSelectedProjectId, setUserSelectedProjectId] = useState<number | null>(null);
  const [query, setQuery] = useState(queryParam || '');
  const [limit, setLimit] = useState<number>(10);
  const [searchResponse, setSearchResponse] = useState<SearchResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const searchMutation = useProjectSearch();
  const autoExecutedKeyRef = useRef<string | null>(null);

  // Auto-select from user interaction, query param, or first available project
  const activeProjectId =
    userSelectedProjectId ??
    (projectParam ? parseInt(projectParam, 10) : null) ??
    (projects && projects.length > 0 ? projects[0].id : null);

  useEffect(() => {
    const trimmedParam = (queryParam || '').trim();
    if (!trimmedParam || !activeProjectId) return;
    const key = `${activeProjectId}:${trimmedParam}`;
    if (autoExecutedKeyRef.current === key) return;
    autoExecutedKeyRef.current = key;
    setQuery(trimmedParam);
    setErrorMessage(null);
    searchMutation
      .mutateAsync({
        projectId: activeProjectId,
        request: { query: trimmedParam, limit: 10 },
      })
      .then((res) => setSearchResponse(res))
      .catch((err: unknown) => {
        const msg = err instanceof Error ? err.message : 'Search failed. Please try again.';
        setErrorMessage(msg);
        setSearchResponse(null);
      });
  }, [queryParam, activeProjectId, searchMutation]);

  const handleSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) {
      setErrorMessage('Please enter a search query');
      return;
    }
    if (!activeProjectId) {
      setErrorMessage('Please select a project to search within');
      return;
    }

    try {
      setErrorMessage(null);
      setSearchParams({
        projectId: activeProjectId.toString(),
        q: trimmed,
      });

      const res = await searchMutation.mutateAsync({
        projectId: activeProjectId,
        request: {
          query: trimmed,
          limit,
        },
      });
      setSearchResponse(res);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Search failed. Please try again.';
      setErrorMessage(msg);
      setSearchResponse(null);
    }
  };

  const handleSuggestedQuery = (suggested: string) => {
    setQuery(suggested);
  };

  return (
    <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6">
      {/* Top Header */}
      <div className="space-y-1">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 flex items-center gap-2">
          <Search className="w-6 h-6 text-indigo-600" />
          <span>Semantic Literature Search</span>
        </h1>
        <p className="text-sm text-slate-500">
          Search across document chunks using 1024-dimensional BGE-M3 vector embeddings and cosine similarity.
        </p>
      </div>

      {/* Search Input Box Card */}
      <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-xs space-y-4">
        <form onSubmit={handleSearch} className="space-y-4">
          <div className="flex flex-col md:flex-row items-stretch md:items-center gap-3">
            {/* Project Selector */}
            <div className="flex items-center gap-2 shrink-0">
              <span className="text-xs font-semibold text-slate-500 flex items-center gap-1 uppercase tracking-wider">
                <Folder className="w-3.5 h-3.5" /> Project:
              </span>
              {isLoadingProjects ? (
                <div className="h-9 w-36 bg-slate-100 rounded-lg animate-pulse" />
              ) : projects && projects.length > 0 ? (
                <select
                  value={activeProjectId || ''}
                  onChange={(e) => setUserSelectedProjectId(Number(e.target.value))}
                  className="px-3 py-2 text-xs font-semibold bg-indigo-50/50 text-indigo-900 border border-indigo-200 rounded-xl focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20"
                >
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              ) : (
                <span className="text-xs text-amber-700 bg-amber-50 px-2 py-1 rounded-md">
                  No projects available
                </span>
              )}
            </div>

            {/* Results Limit */}
            <div className="flex items-center gap-2 shrink-0">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Limit:</span>
              <select
                value={limit}
                onChange={(e) => setLimit(Number(e.target.value))}
                className="px-2.5 py-2 text-xs font-semibold bg-white border border-slate-200 text-slate-900 rounded-xl focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20"
              >
                <option value={5}>Top 5</option>
                <option value={10}>Top 10</option>
                <option value={20}>Top 20</option>
                <option value={50}>Top 50</option>
              </select>
            </div>
          </div>

          {/* Natural Language Query Input */}
          <div className="relative">
            <Search className="w-5 h-5 text-slate-400 absolute left-4 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Ask a question or enter a research concept (e.g. How does self-attention reduce computation?)"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full pl-12 pr-32 py-3.5 text-sm bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all font-medium text-slate-900 placeholder:text-slate-400"
            />
            <div className="absolute right-2.5 top-1/2 -translate-y-1/2">
              <Button
                type="submit"
                variant="primary"
                size="sm"
                isLoading={searchMutation.isPending}
                disabled={!query.trim() || !activeProjectId || searchMutation.isPending}
                className="gap-1.5 px-4"
              >
                <span>Search</span>
              </Button>
            </div>
          </div>
        </form>

        {errorMessage && (
          <div className="p-3 text-xs rounded-xl bg-red-50 text-red-700 border border-red-200 flex items-start gap-2">
            <AlertCircle className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />
            <span>{errorMessage}</span>
          </div>
        )}

        {/* Suggested Queries */}
        {!searchResponse && !searchMutation.isPending && (
          <div className="pt-2 border-t border-slate-100 space-y-2">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
              <HelpCircle className="w-3.5 h-3.5 text-indigo-500" />
              <span>Suggested research queries:</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {[
                'What are the core findings and empirical results?',
                'How does attention mechanism compare to recurrence?',
                'What limitations or failure modes were identified?',
                'What future research directions are proposed?',
              ].map((suggested, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => handleSuggestedQuery(suggested)}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-600 bg-slate-100 hover:bg-indigo-50 hover:text-indigo-700 transition-colors cursor-pointer text-left"
                >
                  {suggested}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Loading State */}
      {searchMutation.isPending && (
        <Card className="p-10 text-center border-indigo-200 bg-indigo-50/30 space-y-3">
          <div className="w-10 h-10 rounded-xl bg-indigo-100 text-indigo-600 flex items-center justify-center mx-auto animate-pulse">
            <Sparkles className="w-5 h-5 animate-spin" />
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-bold text-slate-900">Executing Vector Search</h3>
            <p className="text-xs text-slate-600 max-w-md mx-auto">
              Generating 1024-dimensional query vector with BGE-M3 and scanning project chunks by cosine similarity...
            </p>
          </div>
        </Card>
      )}

      {/* Results List */}
      {searchResponse && !searchMutation.isPending && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Found {searchResponse.total_results} matching {searchResponse.total_results === 1 ? 'passage' : 'passages'} for{' '}
              <span className="text-indigo-600 lowercase">&quot;{searchResponse.query}&quot;</span>
            </p>
          </div>

          {searchResponse.results.length > 0 ? (
            <div className="space-y-4">
              {searchResponse.results.map((result, idx) => {
                const scorePercentage = (result.similarity_score * 100).toFixed(1);
                return (
                  <div
                    key={result.chunk_id}
                    className="bg-white border border-slate-200/80 hover:border-indigo-300 rounded-2xl p-5 shadow-2xs transition-all space-y-3"
                  >
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-100 pb-3">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="w-6 h-6 rounded-md bg-indigo-50 text-indigo-700 font-bold text-xs flex items-center justify-center">
                          #{idx + 1}
                        </span>
                        <div
                          onClick={() => navigate(`/documents/${result.document_id}`)}
                          className="flex items-center gap-1.5 font-semibold text-sm text-slate-900 hover:text-indigo-600 cursor-pointer transition-colors"
                        >
                          <FileText className="w-4 h-4 text-indigo-500" />
                          <span>{result.document_filename}</span>
                          <ExternalLink className="w-3.5 h-3.5 text-slate-400" />
                        </div>
                        <span className="text-xs text-slate-400">
                          ({result.page_number ? `Page ${result.page_number} • ` : ''}Chunk #{result.chunk_index + 1})
                        </span>
                      </div>

                      <div className="flex items-center gap-2">
                        <Badge variant="success" size="sm">
                          {scorePercentage}% match
                        </Badge>
                      </div>
                    </div>

                    <div className="text-xs md:text-sm text-slate-700 leading-relaxed font-sans bg-slate-50/60 p-4 rounded-xl border border-slate-100/80 whitespace-pre-wrap">
                      {result.content}
                    </div>

                    <div className="flex items-center justify-between text-2xs text-slate-400 pt-1">
                      <span>{result.character_count} characters</span>
                      <button
                        onClick={() => navigate(`/documents/${result.document_id}`)}
                        className="inline-flex items-center gap-1 font-semibold text-indigo-600 hover:underline"
                      >
                        View in Document <ArrowRight className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <Card className="p-10 text-center text-slate-500 space-y-2">
              <Search className="w-8 h-8 text-slate-300 mx-auto" />
              <h3 className="text-sm font-semibold text-slate-800">No semantic matches found</h3>
              <p className="text-xs text-slate-500 max-w-sm mx-auto">
                No chunks in this project met the similarity threshold. Try adjusting your query or uploading more papers.
              </p>
            </Card>
          )}
        </div>
      )}
    </div>
  );
};
