import { apiClient } from "./client";
import type { PromptRequest, PromptResponse } from "../types";

export const openaiApi = {
  generate: (request: PromptRequest) => apiClient.post<PromptResponse>("/openai/generate", request),
};
