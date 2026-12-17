import { apiClient } from "./client";
import type { Permission, PermissionCreate } from "../types";

export const permissionsApi = {
  list: (skip = 0, limit = 100) => apiClient.get<Permission[]>(`/permissions/`, { skip, limit }),
  get: (permissionId: number) => apiClient.get<Permission>(`/permissions/${permissionId}`),
  getByName: (name: string) => apiClient.get<Permission>(`/permissions/name/${name}`),
  create: (permission: PermissionCreate) => apiClient.post<Permission>("/permissions/", permission),
  update: (permissionId: number, permission: PermissionCreate) => apiClient.put<Permission>(`/permissions/${permissionId}`, permission),
  delete: (permissionId: number) => apiClient.delete<void>(`/permissions/${permissionId}`),
};
