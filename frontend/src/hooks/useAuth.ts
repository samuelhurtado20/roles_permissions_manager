import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { authApi } from "../api/auth";
import { saveAuth, getStoredToken } from "../utils/auth";
import type { RoleName, User } from "../types";

export const useAuth = () => {
  const [user, setUser] = useState<User | null>(null);
  const [role, setRole] = useState<RoleName | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    const storedToken = getStoredToken();
    if (storedToken) {
      // In a real app, decode token to get user/role
      const stored = JSON.parse(localStorage.getItem("auth_token") || "{}");
      if (stored.role) {
        setUser(stored.user || null);
        setRole(stored.role as RoleName);
        setToken(stored.token || storedToken);
      }
    }
  }, []);

  const login = async (email: string, password: string) => {
    const response = await authApi.login({ email, password });
    const token = response.access_token;
    const payload = JSON.parse(atob(token.split(".")[1])) as { role?: string; sub?: number };
    const roleName = (payload.role || "admin") as RoleName;
    setToken(token);
    setRole(roleName);
    setUser({ id: payload.sub || 1, email, name: email.split("@")[0], is_active: true, project_id: null, role_id: null });
    saveAuth(token, { id: payload.sub || 1, email, name: email.split("@")[0], is_active: true, project_id: null, role_id: null }, roleName);
    navigate("/dashboard");
    return { success: true };
  };

  const logout = useCallback(() => {
    localStorage.removeItem("auth_token");
    setUser(null);
    setRole(null);
    setToken(null);
    navigate("/login");
  }, [navigate]);

  return { user, role, token, login, logout, isAuthenticated: !!token };
};
