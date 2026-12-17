import { apiClient } from "./client";
import type { User, UserCreate } from "../types";

export const usersApi = {
  list: (skip = 0, limit = 100) => apiClient.get<User[]>(`/users/`, { skip, limit }),
  get: (userId: number) => apiClient.get<User>(`/users/${userId}`),
  create: (user: UserCreate) => apiClient.post<User>("/users/", user),
  update: (userId: number, user: UserCreate) => apiClient.put<User>(`/users/${userId}`, user),
  delete: (userId: number) => apiClient.delete<void>(`/users/${userId}`),
};
