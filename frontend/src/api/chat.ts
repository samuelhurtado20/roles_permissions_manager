import { apiClient } from "./client";
import type { ChatRequest, ChatResponse, ChatHistoryResponse } from "../types";

export const chatApi = {
  submit: (question: ChatRequest) => apiClient.post<ChatResponse>("/chat/", question),
  history: (skip = 0, limit = 20) => apiClient.get<ChatHistoryResponse>(`/chat/history`, { skip, limit }),
  getRecord: (recordId: string) => apiClient.get<ChatResponse>(`/chat/history/${recordId}`),
  deleteRecord: (recordId: string) => apiClient.delete<void>(`/chat/${recordId}`),
};
