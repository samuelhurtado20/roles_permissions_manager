import { apiClient } from "./client";
import type { Document, DocumentListResponse, BatchProcessResponse } from "../types";

export const documentsApi = {
  list: (skip = 0, limit = 100) => apiClient.get<DocumentListResponse>(`/documents/`, { skip, limit }),
  process: () => apiClient.post<BatchProcessResponse>("/documents/process", {}),
  delete: (documentId: string) => apiClient.delete<void>(`/documents/${documentId}`),
};
