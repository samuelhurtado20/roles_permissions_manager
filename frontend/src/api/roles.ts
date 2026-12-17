import { apiClient } from "./client";
import type { Role, RoleCreate } from "../types";

export const rolesApi = {
  list: (skip = 0, limit = 100) => apiClient.get<Role[]>(`/roles/`, { skip, limit }),
  get: (roleId: number) => apiClient.get<Role>(`/roles/${roleId}`),
  getByName: (name: string) => apiClient.get<Role>(`/roles/name/${name}`),
  create: (role: RoleCreate) => apiClient.post<Role>("/roles/", role),
  update: (roleId: number, role: RoleCreate) => apiClient.put<Role>(`/roles/${roleId}`, role),
  delete: (roleId: number) => apiClient.delete<void>(`/roles/${roleId}`),
};
