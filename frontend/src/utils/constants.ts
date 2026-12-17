export const API_BASE_URL = "http://localhost:8000";
export const AUTH_TOKEN_KEY = "auth_token";

export const ROLES = {
  ADMIN: "admin" as const,
  STUDENT: "student" as const,
  READER: "reader" as const,
};

export const ROLE_LABELS: Record<string, string> = {
  admin: "Administrador",
  student: "Estudiante",
  reader: "Lector",
};

export const PERMISSIONS = {
  USERS_CREATE: "users:create",
  USERS_READ: "users:read",
  USERS_UPDATE: "users:update",
  USERS_DELETE: "users:delete",
  ROLES_CREATE: "roles:create",
  ROLES_READ: "roles:read",
  ROLES_UPDATE: "roles:update",
  ROLES_DELETE: "roles:delete",
  PERMISSIONS_CREATE: "permissions:create",
  PERMISSIONS_READ: "permissions:read",
  PERMISSIONS_UPDATE: "permissions:update",
  PERMISSIONS_DELETE: "permissions:delete",
  DOCUMENTS_CREATE: "documents:create",
  DOCUMENTS_READ: "documents:read",
  DOCUMENTS_UPDATE: "documents:update",
  DOCUMENTS_DELETE: "documents:delete",
  CHAT_CREATE: "chat:create",
  CHAT_READ: "chat:read",
  CHAT_UPDATE: "chat:update",
  CHAT_DELETE: "chat:delete",
  ADMIN_ALL: "admin:all",
};

export const ROLE_PERMISSIONS: Record<string, string[]> = {
  admin: [
    "users:create", "users:read", "users:update", "users:delete",
    "roles:create", "roles:read", "roles:update", "roles:delete",
    "permissions:create", "permissions:read", "permissions:update", "permissions:delete",
    "documents:create", "documents:read", "documents:update", "documents:delete",
    "chat:create", "chat:read", "chat:update", "chat:delete",
    "admin:all",
  ],
  student: [
    "users:read", "users:update",
    "documents:read",
    "chat:create", "chat:read",
  ],
  reader: [
    "users:read",
    "roles:read",
    "permissions:read",
    "documents:read",
    "chat:read",
  ],
};

export const hasPermission = (role: string | null, permission: string): boolean => {
  if (!role) return false;
  if (role === "admin") return true;
  return ROLE_PERMISSIONS[role]?.includes(permission) ?? false;
};
