import { useState } from "react";
import { Avatar, Button, Tooltip } from "antd";
import { MenuOutlined, LogoutOutlined } from "@ant-design/icons";
import { useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { RoleBadge } from "./RoleBadge";
import { Sidebar } from "./Sidebar";

const pageTitles: Record<string, string> = {
  "/dashboard": "Panel de control",
  "/chat": "Asistente",
  "/documents": "Documentos",
  "/openai": "OpenAI",
  "/users": "Usuarios",
  "/users/create": "Crear usuario",
  "/roles": "Roles",
  "/roles/create": "Crear rol",
  "/permissions": "Permisos",
  "/permissions/create": "Crear permiso",
  "/projects": "Proyectos",
  "/projects/create": "Crear proyecto",
};

const selectedPathFor = (pathname: string) => {
  if (pathname === "/") return "/dashboard";
  return pathname;
};

export const Layout = ({ children }: { children: React.ReactNode }) => {
  const { user, role, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const activePath = selectedPathFor(location.pathname);
  const title = pageTitles[activePath] ?? "UBV Chatbot";
  const initials = (user?.name || user?.email || "U")
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();

  const handleNavigate = (path: string) => {
    navigate(path);
    setSidebarOpen(false);
  };

  return (
    <div className="app-shell">
      {sidebarOpen && (
        <button
          aria-label="Cerrar menú"
          className="app-sidebar-backdrop"
          onClick={() => setSidebarOpen(false)}
          type="button"
        />
      )}
      <Sidebar
        activePath={activePath}
        isOpen={sidebarOpen}
        onNavigate={handleNavigate}
        role={role}
      />
      <div className="app-main">
        <header className="app-topbar">
          <div className="app-topbar-leading">
            <Button
              aria-label="Abrir menú"
              className="app-mobile-menu-button"
              icon={<MenuOutlined />}
              onClick={() => setSidebarOpen(true)}
              type="text"
            />
            <div>
              <span className="app-eyebrow">UBV · ESPACIO DE TRABAJO</span>
              <h1 className="app-page-title">{title}</h1>
            </div>
          </div>
          <div className="app-account">
            <RoleBadge role={role} />
            <Avatar className="app-avatar">{initials}</Avatar>
            <div className="app-account-info">
              <strong>{user?.name || "Usuario"}</strong>
              <span>{user?.email || role || "Sesión activa"}</span>
            </div>
            <Tooltip title="Cerrar sesión">
              <Button
                aria-label="Cerrar sesión"
                className="app-logout-button"
                icon={<LogoutOutlined />}
                onClick={logout}
                type="text"
              />
            </Tooltip>
          </div>
        </header>
        <main className="app-content">
          <div className="app-content-inner">{children}</div>
        </main>
      </div>
    </div>
  );
};
