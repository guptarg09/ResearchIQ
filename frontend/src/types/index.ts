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
  page_number?: number | null;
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

export interface RagCitation {
  document_id: number;
  document_filename: string;
  chunk_id: number;
  chunk_index: number;
  page_number?: number | null;
  similarity_score: number;
  excerpt?: string | null;
}

export interface ConversationMessage {
  id: number;
  conversation_id: number;
  role: 'user' | 'assistant';
  content: string;
  citations: RagCitation[];
  created_at: string;
}

export interface ConversationSummary {
  id: number;
  project_id: number;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ConversationDetail {
  id: number;
  project_id: number;
  title: string;
  created_at: string;
  updated_at: string;
  messages: ConversationMessage[];
}

export interface RagQueryRequest {
  query: string;
  conversation_id?: number | null;
  top_k?: number;
}

export interface RagQueryResponse {
  conversation_id: number;
  project_id: number;
  query: string;
  answer: string;
  grounded: boolean;
  citations: RagCitation[];
  retrieved_chunks_count: number;
  user_message: ConversationMessage;
  assistant_message: ConversationMessage;
}

