import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import {
  Sparkles,
  Search,
  CheckCircle2,
  Clock,
  ArrowRight,
  BookOpen,
} from 'lucide-react';

export const AIResearchPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 flex items-center gap-2">
              <Sparkles className="w-6 h-6 text-indigo-600" />
              <span>AI Research Assistant</span>
            </h1>
            <Badge variant="accent" size="sm">
              Milestone 7 Roadmap
            </Badge>
          </div>
          <p className="text-sm text-slate-500">
            Multi-document synthesis, comparative analysis, and citation-backed question answering.
          </p>
        </div>
      </div>

      {/* Roadmap & Status Banner */}
      <Card className="border-indigo-200 bg-gradient-to-br from-indigo-50/60 via-white to-white p-6 shadow-xs space-y-4">
        <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
          <div className="space-y-2 max-w-2xl">
            <div className="flex items-center gap-2 text-indigo-700 font-semibold text-sm">
              <Clock className="w-4 h-4" />
              <span>In Development: Citation-Grounded RAG Pipeline</span>
            </div>
            <p className="text-xs md:text-sm text-slate-600 leading-relaxed">
              ResearchIQ prioritizes factual correctness and citation integrity. The conversational assistant will only be activated with strictly grounded multi-document synthesis referencing validated chunk IDs to eliminate hallucinations.
            </p>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <span className="text-xs font-semibold px-2.5 py-1 rounded-lg bg-amber-50 text-amber-800 border border-amber-200 flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-amber-600" /> Planned for Milestone 7
            </span>
          </div>
        </div>
      </Card>

      {/* Pipeline Status Breakdown */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {/* Stage 1 */}
        <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs space-y-3">
          <div className="flex items-center justify-between">
            <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <CheckCircle2 className="w-4 h-4" />
            </div>
            <Badge variant="success" size="sm">
              Operational
            </Badge>
          </div>
          <div>
            <h3 className="font-bold text-sm text-slate-900">Document Processing</h3>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              Text extraction, recursive chunking, and 1024-dimensional BGE-M3 vector generation are live.
            </p>
          </div>
        </div>

        {/* Stage 2 */}
        <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs space-y-3">
          <div className="flex items-center justify-between">
            <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <CheckCircle2 className="w-4 h-4" />
            </div>
            <Badge variant="success" size="sm">
              Operational
            </Badge>
          </div>
          <div>
            <h3 className="font-bold text-sm text-slate-900">Semantic Vector Retrieval</h3>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              Cosine-distance nearest-neighbor chunk retrieval is active via PostgreSQL pgvector.
            </p>
          </div>
        </div>

        {/* Stage 3 */}
        <div className="bg-white border border-indigo-200 rounded-2xl p-5 shadow-2xs space-y-3 bg-indigo-50/20">
          <div className="flex items-center justify-between">
            <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center">
              <Clock className="w-4 h-4" />
            </div>
            <Badge variant="accent" size="sm">
              Milestone 7
            </Badge>
          </div>
          <div>
            <h3 className="font-bold text-sm text-slate-900">Citation Grounding</h3>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              Multi-document synthesis connecting retrieved chunk citations with verified provenance.
            </p>
          </div>
        </div>
      </div>

      {/* Available Working Alternatives */}
      <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-xs space-y-4">
        <h2 className="text-base font-bold text-slate-900">Available Research Capabilities Today</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div
            onClick={() => navigate('/search')}
            className="p-4 rounded-xl border border-slate-100 bg-slate-50/70 hover:bg-slate-50 hover:border-indigo-200 transition-all cursor-pointer flex flex-col justify-between space-y-3 group"
          >
            <div className="space-y-1.5">
              <div className="flex items-center gap-2 text-indigo-600 font-semibold text-sm">
                <Search className="w-4 h-4" />
                <span>Semantic Literature Search</span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">
                Execute natural-language questions to find the most relevant chunk passages ranked by vector similarity across your project papers.
              </p>
            </div>
            <div className="flex items-center gap-1 text-xs font-semibold text-indigo-600 group-hover:translate-x-1 transition-transform">
              <span>Go to Semantic Search</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </div>
          </div>

          <div
            onClick={() => navigate('/papers')}
            className="p-4 rounded-xl border border-slate-100 bg-slate-50/70 hover:bg-slate-50 hover:border-indigo-200 transition-all cursor-pointer flex flex-col justify-between space-y-3 group"
          >
            <div className="space-y-1.5">
              <div className="flex items-center gap-2 text-indigo-600 font-semibold text-sm">
                <BookOpen className="w-4 h-4" />
                <span>Executive Summaries & Short Notes</span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">
                Browse auto-extracted conceptual outlines, definitions glossaries, key empirical findings, and study notes for each uploaded paper.
              </p>
            </div>
            <div className="flex items-center gap-1 text-xs font-semibold text-indigo-600 group-hover:translate-x-1 transition-transform">
              <span>Browse Papers & Summaries</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
