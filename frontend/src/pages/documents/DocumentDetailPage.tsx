import React, { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useDocument, useRetryDocumentProcessing } from '../../features/documents/hooks';
import { documentsApi } from '../../features/documents/api';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import {
  ArrowLeft,
  Sparkles,
  BookOpen,
  FileText,
  Download,
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  Clock,
  Layers,
  Lightbulb,
  Bookmark,
  Hash,
} from 'lucide-react';

export const DocumentDetailPage: React.FC = () => {
  const { documentId } = useParams<{ documentId: string }>();
  const navigate = useNavigate();
  const idNum = documentId ? parseInt(documentId, 10) : null;

  const [activeTab, setActiveTab] = useState<'summary' | 'notes' | 'raw'>('summary');
  const [isDownloading, setIsDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  const { data: document, isLoading, isError, error, refetch } = useDocument(idNum);
  const retryMutation = useRetryDocumentProcessing();

  if (isLoading) {
    return (
      <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6 animate-pulse">
        <div className="h-6 w-32 bg-slate-200 rounded-md" />
        <div className="h-14 w-full bg-slate-200 rounded-xl" />
        <div className="h-64 w-full bg-slate-100 rounded-xl" />
      </div>
    );
  }

  if (isError || !document) {
    return (
      <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-4">
        <Button variant="ghost" onClick={() => navigate(-1)} className="gap-2 text-slate-600">
          <ArrowLeft className="w-4 h-4" /> Back
        </Button>
        <Card className="p-8 text-center border-red-200 bg-red-50/50">
          <AlertTriangle className="w-10 h-10 text-red-500 mx-auto mb-3" />
          <h2 className="text-lg font-bold text-slate-800">Document Not Found</h2>
          <p className="text-sm text-slate-600 mt-1 max-w-md mx-auto">
            {error instanceof Error ? error.message : 'The requested document does not exist or you do not have permission to access it.'}
          </p>
          <Button variant="primary" onClick={() => navigate('/')} className="mt-4">
            Return to Dashboard
          </Button>
        </Card>
      </div>
    );
  }

  const isProcessing = document.status === 'pending' || document.status === 'processing';
  const isCompleted = document.status === 'completed';
  const isFailed = document.status === 'failed';

  const summary = document.summary;
  const notes = document.structured_notes;

  const handleRetry = async () => {
    if (idNum) {
      await retryMutation.mutateAsync(idNum);
      refetch();
    }
  };

  const handleDownload = async () => {
    if (!idNum || !document) return;
    try {
      setDownloadError(null);
      setIsDownloading(true);
      await documentsApi.downloadDocument(idNum, document.filename);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to download file.';
      setDownloadError(msg);
    } finally {
      setIsDownloading(false);
    }
  };

  return (
    <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6">
      {/* Top Breadcrumb & Actions */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => navigate(-1)}
          className="gap-2 text-slate-500 hover:text-slate-800 self-start"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Documents
        </Button>

        <div className="flex items-center gap-2.5">
          {isFailed && (
            <Button
              variant="outline"
              size="sm"
              onClick={handleRetry}
              isLoading={retryMutation.isPending}
              className="gap-1.5 border-red-300 text-red-700 hover:bg-red-50"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Retry Processing
            </Button>
          )}

          <Button
            variant="outline"
            size="sm"
            onClick={handleDownload}
            isLoading={isDownloading}
            className="gap-1.5 text-slate-700"
          >
            <Download className="w-3.5 h-3.5" /> Download File
          </Button>
        </div>
      </div>

      {downloadError && (
        <div className="p-3 text-xs rounded-xl bg-red-50 text-red-700 border border-red-200 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-red-500 shrink-0" />
          <span>{downloadError}</span>
        </div>
      )}

      {/* Document Header Card */}
      <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-xs space-y-4">
        <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
          <div className="space-y-1.5 max-w-3xl">
            <div className="flex items-center gap-2.5 flex-wrap">
              <span className="text-xs font-semibold px-2.5 py-0.5 rounded-md bg-indigo-50 text-indigo-700 border border-indigo-100 uppercase tracking-wider">
                {document.file_type.replace('application/', '').replace('text/', '')}
              </span>

              {isProcessing && (
                <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200 animate-pulse">
                  <Clock className="w-3.5 h-3.5 animate-spin" />
                  Analyzing document with AI...
                </span>
              )}

              {isCompleted && (
                <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                  Processed & Ready
                </span>
              )}

              {isFailed && (
                <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-0.5 rounded-full bg-red-50 text-red-700 border border-red-200">
                  <AlertTriangle className="w-3.5 h-3.5 text-red-500" />
                  Processing Failed
                </span>
              )}
            </div>

            <h1 className="text-xl md:text-2xl font-bold tracking-tight text-slate-900 break-words">
              {summary?.title || document.filename}
            </h1>

            <p className="text-xs text-slate-500">
              Filename: <span className="font-mono text-slate-600">{document.filename}</span> • Size:{' '}
              {(document.file_size / (1024 * 1024)).toFixed(2)} MB • Pages:{' '}
              {document.page_count ?? 'N/A'} • Uploaded:{' '}
              {new Date(document.created_at).toLocaleDateString(undefined, {
                month: 'short',
                day: 'numeric',
                year: 'numeric',
              })}
            </p>
          </div>
        </div>

        {isFailed && document.error_message && (
          <div className="p-3.5 text-xs rounded-xl bg-red-50 text-red-800 border border-red-200 flex items-start gap-2.5">
            <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold">Processing error encountered</p>
              <p className="mt-0.5 text-red-700">{document.error_message}</p>
            </div>
          </div>
        )}

        {/* Tab Navigation */}
        <div className="flex border-b border-slate-200 pt-2 gap-2">
          <button
            onClick={() => setActiveTab('summary')}
            className={`pb-3 px-4 text-sm font-semibold border-b-2 flex items-center gap-2 transition-colors ${
              activeTab === 'summary'
                ? 'border-indigo-600 text-indigo-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <Sparkles className="w-4 h-4" />
            <span>Executive Summary</span>
          </button>

          <button
            onClick={() => setActiveTab('notes')}
            className={`pb-3 px-4 text-sm font-semibold border-b-2 flex items-center gap-2 transition-colors ${
              activeTab === 'notes'
                ? 'border-indigo-600 text-indigo-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <BookOpen className="w-4 h-4" />
            <span>Structured Short Notes</span>
          </button>

          <button
            onClick={() => setActiveTab('raw')}
            className={`pb-3 px-4 text-sm font-semibold border-b-2 flex items-center gap-2 transition-colors ${
              activeTab === 'raw'
                ? 'border-indigo-600 text-indigo-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <FileText className="w-4 h-4" />
            <span>Source Content</span>
          </button>
        </div>
      </div>

      {/* Processing Banner (if in flight) */}
      {isProcessing && (
        <Card className="p-6 border-indigo-200 bg-indigo-50/40 text-center space-y-3">
          <div className="w-10 h-10 rounded-xl bg-indigo-100 text-indigo-600 flex items-center justify-center mx-auto animate-pulse">
            <Sparkles className="w-5 h-5 animate-spin" />
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-bold text-slate-900">AI Intelligence Pipeline in Progress</h3>
            <p className="text-xs text-slate-600 max-w-lg mx-auto">
              We are extracting text, creating semantic chunk vectors with BGE-M3, generating an executive summary, and structuring short study notes. This page automatically updates upon completion.
            </p>
          </div>
        </Card>
      )}

      {/* Tab 1: Executive Summary */}
      {activeTab === 'summary' && (
        <div className="space-y-6">
          {summary ? (
            <>
              {/* Executive Overview Card */}
              <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
                <div className="flex items-center justify-between gap-4">
                  <div className="flex items-center gap-2 text-indigo-600 font-semibold text-sm">
                    <Sparkles className="w-4 h-4" />
                    <span>Executive Synthesis</span>
                  </div>
                  {summary.main_topic && (
                    <Badge variant="accent" size="sm">
                      Topic: {summary.main_topic}
                    </Badge>
                  )}
                </div>

                <div className="text-slate-700 leading-relaxed text-sm md:text-base whitespace-pre-line bg-slate-50/70 p-5 rounded-xl border border-slate-100">
                  {summary.executive_summary}
                </div>
              </div>

              {/* 2-Column Findings & Arguments */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Key Findings */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-3">
                  <div className="flex items-center gap-2 text-emerald-600 font-semibold text-sm">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Key Findings & Results</span>
                  </div>
                  {summary.key_findings && summary.key_findings.length > 0 ? (
                    <ul className="space-y-2.5">
                      {summary.key_findings.map((item, idx) => (
                        <li key={idx} className="flex items-start gap-2.5 text-xs md:text-sm text-slate-700">
                          <span className="w-5 h-5 rounded-full bg-emerald-50 text-emerald-700 flex items-center justify-center font-bold text-xs shrink-0 mt-0.5">
                            {idx + 1}
                          </span>
                          <span className="leading-relaxed">{item}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs text-slate-400 italic">No explicit findings identified.</p>
                  )}
                </div>

                {/* Key Arguments */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-3">
                  <div className="flex items-center gap-2 text-blue-600 font-semibold text-sm">
                    <Lightbulb className="w-4 h-4" />
                    <span>Key Theoretical Arguments</span>
                  </div>
                  {summary.key_arguments && summary.key_arguments.length > 0 ? (
                    <ul className="space-y-2.5">
                      {summary.key_arguments.map((item, idx) => (
                        <li key={idx} className="flex items-start gap-2.5 text-xs md:text-sm text-slate-700">
                          <span className="w-1.5 h-1.5 rounded-full bg-blue-500 shrink-0 mt-2" />
                          <span className="leading-relaxed">{item}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs text-slate-400 italic">No arguments identified.</p>
                  )}
                </div>
              </div>

              {/* Conclusions Card */}
              {summary.conclusions && summary.conclusions.length > 0 && (
                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-3">
                  <div className="flex items-center gap-2 text-violet-600 font-semibold text-sm">
                    <Bookmark className="w-4 h-4" />
                    <span>Conclusions & Implications</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {summary.conclusions.map((item, idx) => (
                      <div
                        key={idx}
                        className="p-3.5 rounded-xl bg-violet-50/50 border border-violet-100 text-xs md:text-sm text-slate-700 leading-relaxed"
                      >
                        {item}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            !isProcessing && (
              <Card className="p-8 text-center text-slate-500">
                <Sparkles className="w-8 h-8 text-slate-300 mx-auto mb-2" />
                <p className="text-sm font-medium">Summary not available for this document.</p>
              </Card>
            )
          )}
        </div>
      )}

      {/* Tab 2: Structured Short Notes */}
      {activeTab === 'notes' && (
        <div className="space-y-6">
          {notes ? (
            <>
              {/* Concept Tags Header */}
              {notes.important_concepts && notes.important_concepts.length > 0 && (
                <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs space-y-2.5">
                  <div className="flex items-center gap-2 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                    <Hash className="w-3.5 h-3.5" />
                    <span>Important Concepts & Frameworks</span>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {notes.important_concepts.map((concept, idx) => (
                      <span
                        key={idx}
                        className="px-3 py-1 rounded-lg text-xs font-semibold bg-indigo-50 text-indigo-700 border border-indigo-100 hover:bg-indigo-100 transition-colors"
                      >
                        {concept}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Terms & Definitions */}
              {notes.definitions && notes.definitions.length > 0 && (
                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
                  <div className="flex items-center gap-2 text-indigo-600 font-semibold text-sm">
                    <BookOpen className="w-4 h-4" />
                    <span>Core Definitions & Glossary</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {notes.definitions.map((def, idx) => (
                      <div
                        key={idx}
                        className="p-4 rounded-xl border border-slate-100 bg-slate-50/60 space-y-1.5"
                      >
                        <h4 className="text-sm font-bold text-slate-900">
                          {def.term}
                        </h4>
                        <p className="text-xs text-slate-600 leading-relaxed">{def.definition}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* 2-Column: Key Points & Topic Headings */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Key Bulleted Points */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-3">
                  <div className="flex items-center gap-2 text-slate-800 font-semibold text-sm">
                    <Layers className="w-4 h-4 text-indigo-600" />
                    <span>Key Study Points</span>
                  </div>
                  {notes.key_points && notes.key_points.length > 0 ? (
                    <ul className="space-y-2.5">
                      {notes.key_points.map((pt, idx) => (
                        <li key={idx} className="flex items-start gap-2.5 text-xs md:text-sm text-slate-700">
                          <span className="w-1.5 h-1.5 rounded-full bg-indigo-500 shrink-0 mt-2" />
                          <span className="leading-relaxed">{pt}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs text-slate-400 italic">No points extracted.</p>
                  )}
                </div>

                {/* Topic Outline */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-3">
                  <div className="flex items-center gap-2 text-slate-800 font-semibold text-sm">
                    <Bookmark className="w-4 h-4 text-amber-600" />
                    <span>Topic Outline & Sections</span>
                  </div>
                  {notes.topic_headings && notes.topic_headings.length > 0 ? (
                    <div className="space-y-2">
                      {notes.topic_headings.map((heading, idx) => (
                        <div
                          key={idx}
                          className="px-3.5 py-2.5 rounded-lg border border-slate-100 bg-amber-50/30 text-xs md:text-sm font-medium text-slate-800 flex items-center gap-2.5"
                        >
                          <span className="text-xs font-bold text-amber-600">{idx + 1}.</span>
                          <span>{heading}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-400 italic">No section headings detected.</p>
                  )}
                </div>
              </div>

              {/* Actionable Takeaways */}
              {notes.takeaways && notes.takeaways.length > 0 && (
                <div className="bg-gradient-to-r from-emerald-50/60 to-teal-50/60 border border-emerald-200 rounded-2xl p-6 shadow-xs space-y-3">
                  <div className="flex items-center gap-2 text-emerald-800 font-semibold text-sm">
                    <Lightbulb className="w-4 h-4 text-emerald-600" />
                    <span>Actionable Takeaways</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {notes.takeaways.map((takeaway, idx) => (
                      <div
                        key={idx}
                        className="p-3.5 rounded-xl bg-white border border-emerald-100 text-xs md:text-sm text-slate-800 leading-relaxed shadow-2xs"
                      >
                        {takeaway}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            !isProcessing && (
              <Card className="p-8 text-center text-slate-500">
                <BookOpen className="w-8 h-8 text-slate-300 mx-auto mb-2" />
                <p className="text-sm font-medium">Structured notes not available for this document.</p>
              </Card>
            )
          )}
        </div>
      )}

      {/* Tab 3: Source Content */}
      {activeTab === 'raw' && (
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-800 flex items-center gap-2">
              <FileText className="w-4 h-4 text-indigo-600" />
              <span>Extracted Text Content</span>
            </h3>
            <span className="text-xs text-slate-400 font-mono">
              {document.extracted_text?.length.toLocaleString() ?? 0} characters
            </span>
          </div>

          <div className="p-4 rounded-xl bg-slate-50 border border-slate-100 max-h-[600px] overflow-y-auto font-mono text-xs text-slate-700 whitespace-pre-wrap leading-relaxed">
            {document.extracted_text || 'No text extracted.'}
          </div>
        </div>
      )}
    </div>
  );
};

