import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import {
  Share2,
  Search,
  BookOpen,
  Clock,
  ArrowRight,
  Network,
} from 'lucide-react';

export const KnowledgeGraphPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 flex items-center gap-2">
              <Share2 className="w-6 h-6 text-indigo-600" />
              <span>Knowledge Graph</span>
            </h1>
            <Badge variant="accent" size="sm">
              Milestone 9 Roadmap
            </Badge>
          </div>
          <p className="text-sm text-slate-500">
            Explore conceptual linkages, author citations, and literature relationships.
          </p>
        </div>
      </div>

      {/* Roadmap & Status Banner */}
      <Card className="border-indigo-200 bg-gradient-to-br from-indigo-50/60 via-white to-white p-6 shadow-xs space-y-4">
        <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
          <div className="space-y-2 max-w-2xl">
            <div className="flex items-center gap-2 text-indigo-700 font-semibold text-sm">
              <Network className="w-4 h-4" />
              <span>Entity Extraction & Cross-Document Citation Graph</span>
            </div>
            <p className="text-xs md:text-sm text-slate-600 leading-relaxed">
              ResearchIQ graphs will be generated from verified named entity recognition (NER), author citation networks, and shared vector cluster neighborhoods across your research papers. In adherence to architectural integrity, fake or mocked graph nodes are never rendered.
            </p>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <span className="text-xs font-semibold px-2.5 py-1 rounded-lg bg-amber-50 text-amber-800 border border-amber-200 flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-amber-600" /> Planned for Milestone 9
            </span>
          </div>
        </div>
      </Card>

      {/* Working Alternatives */}
      <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-xs space-y-4">
        <h2 className="text-base font-bold text-slate-900">Explore Literature Relationships Today</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div
            onClick={() => navigate('/papers')}
            className="p-4 rounded-xl border border-slate-100 bg-slate-50/70 hover:bg-slate-50 hover:border-indigo-200 transition-all cursor-pointer flex flex-col justify-between space-y-3 group"
          >
            <div className="space-y-1.5">
              <div className="flex items-center gap-2 text-indigo-600 font-semibold text-sm">
                <BookOpen className="w-4 h-4" />
                <span>Paper Summaries & Concepts</span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">
                Inspect structured summaries, key findings, and concepts extracted from each research paper.
              </p>
            </div>
            <div className="flex items-center gap-1 text-xs font-semibold text-indigo-600 group-hover:translate-x-1 transition-transform">
              <span>Browse Papers</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </div>
          </div>

          <div
            onClick={() => navigate('/search')}
            className="p-4 rounded-xl border border-slate-100 bg-slate-50/70 hover:bg-slate-50 hover:border-indigo-200 transition-all cursor-pointer flex flex-col justify-between space-y-3 group"
          >
            <div className="space-y-1.5">
              <div className="flex items-center gap-2 text-indigo-600 font-semibold text-sm">
                <Search className="w-4 h-4" />
                <span>Cross-Document Semantic Retrieval</span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">
                Connect related ideas across different papers using nearest-neighbor similarity on dense 1024-dimensional vectors.
              </p>
            </div>
            <div className="flex items-center gap-1 text-xs font-semibold text-indigo-600 group-hover:translate-x-1 transition-transform">
              <span>Search Across Papers</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
