/**
 * ResearchIQ Domain Entity Types (Aligned with Backend Schemas)
 */

export interface User {
  id: number;
  email: string;
  supabase_user_id: string;
  created_at: string;
}

export interface Project {
  id: number;
  owner_id: number;
  name: string;
  description: string | null;
  created_at: string;
  updated_at?: string;
}

export type DocumentProcessingStatus = 'pending' | 'processing' | 'completed' | 'failed';

export interface DocumentItem {
  id: number;
  project_id: number;
  owner_id: number;
  filename: string;
  file_type: string;
  file_size: number;
  page_count: number | null;
  status: DocumentProcessingStatus;
  error_message: string | null;
  processing_attempts: number;
  last_processed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface TermDefinition {
  term: string;
  definition: string;
}

export interface DocumentSummary {
  title: string | null;
  executive_summary: string;
  main_topic: string;
  key_findings: string[];
  key_arguments: string[];
  conclusions: string[];
}

export interface DocumentNotes {
  title: string | null;
  topic_headings: string[];
  key_points: string[];
  definitions: TermDefinition[];
  important_concepts: string[];
  takeaways: string[];
}

export interface DocumentDetail extends DocumentItem {
  extracted_text: string | null;
  summary: DocumentSummary | null;
  structured_notes: DocumentNotes | null;
}

export interface SearchRequest {
  query: string;
  limit?: number;
}

export interface SearchResultItem {
  chunk_id: number;
  document_id: number;
  document_filename: string;
  chunk_index: number;
  content: string;
  character_count: number;
  chunk_metadata: Record<string, unknown> | null;
  similarity_score: number;
}

export interface SearchResponse {
  query: string;
  project_id: number;
  total_results: number;
  results: SearchResultItem[];
}

