import { apiClient } from "./client";
import type { LoginRequest, AuthTokenResponse } from "../types";

export const authApi = {
  login: (credentials: LoginRequest) => apiClient.post<AuthTokenResponse>("/auth/login", credentials),
};
