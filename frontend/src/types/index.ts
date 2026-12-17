export type RoleName = "admin" | "student" | "reader";

export interface User {
  id: number;
  email: string;
  name: string;
  is_active: boolean;
  project_id: number | null;
  role_id: number | null;
  created_at?: string;
}

export interface Role {
  id: number;
  name: string;
  description: string | null;
  is_active: boolean;
  created_at?: string;
  updated_at?: string | null;
}

export interface Permission {
  id: number;
  name: string;
  description: string | null;
  category: string;
  is_active: boolean;
  created_at?: string;
  updated_at?: string | null;
}

export interface Project {
  id: number;
  name: string;
  description: string | null;
  created_at: string;
}

export interface ChatRecord {
  id: string;
  question: string;
  answer: string;
  source_type: string;
  similarity_score: number | null;
  created_at: string;
}

export interface ChatHistoryResponse {
  records: ChatRecord[];
  total: number;
  page: number;
  pages: number;
}

export interface Document {
  id: string;
  filename: string;
  doc_type: string;
  nivel_egreso: string;
  vigente: boolean;
  total_chunks: number;
  status: string;
  error_message: string | null;
  processed_at: string;
}

export interface DocumentListResponse {
  records: Document[];
  total: number;
  page: number;
  pages: number;
}

export interface BatchProcessDetail {
  filename: string;
  status: string;
  chunks_created: number;
  moved_to: string | null;
  error: string | null;
}

export interface BatchProcessResponse {
  total_found: number;
  processed: number;
  skipped_duplicate: number;
  failed: number;
  details: BatchProcessDetail[];
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface UserCreate {
  email: string;
  name: string;
  is_active: boolean;
  password: string;
}

export interface RoleCreate {
  name: string;
  description?: string | null;
  is_active: boolean;
}

export interface PermissionCreate {
  name: string;
  description?: string | null;
  category: string;
  is_active: boolean;
}

export interface ProjectCreate {
  name: string;
  description?: string | null;
}

export interface ChatRequest {
  question: string;
}

export interface ChatResponse {
  id: string;
  question: string;
  answer: string;
  source_type: string;
  similarity_score: number | null;
  created_at: string;
}

export interface PromptRequest {
  prompt: string;
}

export interface PromptResponse {
  response: string;
  model: string;
}

export interface ApiError {
  detail?: string;
  status?: number;
}
