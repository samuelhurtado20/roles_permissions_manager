import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { authApi } from "../api/auth";
import { saveAuth, getStoredRole, getStoredToken, getStoredUser } from "../utils/auth";
import type { RoleName, User } from "../types";

export const useAuth = () => {
  const [user, setUser] = useState<User | null>(null);
  const [role, setRole] = useState<RoleName | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const storedToken = getStoredToken();
    const storedRole = getStoredRole();

    if (storedToken && storedRole) {
      setUser(getStoredUser());
      setRole(storedRole);
      setToken(storedToken);
    }

    setIsLoading(false);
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

  return { user, role, token, login, logout, isAuthenticated: !!token, isLoading };
};
