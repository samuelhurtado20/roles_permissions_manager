import { apiClient } from "./client";
import type { Project, ProjectCreate } from "../types";

export const projectsApi = {
  list: () => apiClient.get<Project[]>(`/projects/`),
  get: (projectId: number) => apiClient.get<Project>(`/projects/${projectId}`),
  create: (project: ProjectCreate) => apiClient.post<Project>(`/projects/`, project),
  update: (projectId: number, project: ProjectCreate) => apiClient.put<Project>(`/projects/${projectId}`, project),
  delete: (projectId: number) => apiClient.delete<void>(`/projects/${projectId}`),
};
