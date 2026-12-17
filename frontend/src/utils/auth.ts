import type { User, RoleName } from "../types";

export const AUTH_TOKEN_KEY = "auth_token";

export interface AuthState {
  user: User | null;
  role: RoleName | null;
  token: string | null;
}

export const getStoredToken = (): string | null => {
  try {
    const raw = localStorage.getItem(AUTH_TOKEN_KEY);
    if (!raw) return null;
    const data = JSON.parse(raw);
    return data.token || data.access_token || null;
  } catch {
    return null;
  }
};

export const getStoredUser = (): User | null => {
  try {
    const raw = localStorage.getItem(AUTH_TOKEN_KEY);
    if (!raw) return null;
    const data = JSON.parse(raw);
    return data.user || null;
  } catch {
    return null;
  }
};

export const getStoredRole = (): RoleName | null => {
  try {
    const raw = localStorage.getItem(AUTH_TOKEN_KEY);
    if (!raw) return null;
    const data = JSON.parse(raw);
    return data.role || null;
  } catch {
    return null;
  }
};

export const saveAuth = (token: string, user: User, role: RoleName): void => {
  localStorage.setItem(
    AUTH_TOKEN_KEY,
    JSON.stringify({ token, user, role })
  );
};

export const clearAuth = (): void => {
  localStorage.removeItem(AUTH_TOKEN_KEY);
};
