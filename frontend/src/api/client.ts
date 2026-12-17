import type { ApiError } from "../types";
import { getStoredToken } from "../utils/auth";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export class ApiErrorResponse extends Error {
  status: number;
  detail?: string;

  constructor(status: number, data: { detail?: string } | null) {
    super(data?.detail || `API error: ${status}`);
    this.status = status;
    this.detail = data?.detail;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...((options.headers as Record<string, string>) || {}),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => null);
    throw new ApiErrorResponse(response.status, errorData);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export const apiClient = {
  get: <T>(path: string, queryParams?: Record<string, string | number>) => {
    const query = queryParams
      ? "?" + new URLSearchParams(
          Object.entries(queryParams).reduce((acc, [k, v]) => ({ ...acc, [k]: String(v) }), {})
        ).toString()
      : "";
    return request<T>(`${path}${query}`);
  },
  post: <T>(path: string, body: unknown) =>
    request<T>(path, { method: "POST", body: JSON.stringify(body) }),
  put: <T>(path: string, body: unknown) =>
    request<T>(path, { method: "PUT", body: JSON.stringify(body) }),
  delete: <T>(path: string) =>
    request<T>(path, { method: "DELETE" }),
};
