import { Layout as AntLayout, Menu } from "antd";
import { useLocation } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { RoleBadge } from "./RoleBadge";

export const Layout = ({ children }: { children: React.ReactNode }) => {
  const { role } = useAuth();
  const location = useLocation();

  // Role-based navigation items
  const navItems = [
    { path: "/dashboard", label: "Dashboard", roles: ["admin", "student", "reader"] },
    { path: "/chat", label: "Chat", roles: ["admin", "student"] },
    { path: "/documents", label: "Documentos", roles: ["admin", "student", "reader"] },
    { path: "/users", label: "Usuarios", roles: ["admin"] },
    { path: "/roles", label: "Roles", roles: ["admin", "reader"] },
    { path: "/permissions", label: "Permisos", roles: ["admin", "reader"] },
    { path: "/projects", label: "Proyectos", roles: ["admin"] },
    { path: "/openai", label: "OpenAI", roles: ["admin", "student"] },
  ];

  const visibleItems = navItems.filter(item => {
    if (item.roles.includes("admin") && role !== "admin") return false;
    if (item.roles.includes("student") && role === "reader") return false;
    if (item.roles.includes("reader") && role === "student") return false;
    return true;
  });

  return (
    <AntLayout style={{ minHeight: "100vh" }}>
      <AntLayout.Header style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div style={{ fontWeight: "bold", fontSize: 18 }}>UBV RAG</div>
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <RoleBadge role={role} />
          <span style={{ color: "#64748b", fontSize: 14 }}>{role}</span>
        </div>
      </AntLayout.Header>
      <AntLayout>
        <Menu
          mode="inline"
          selectedKeys={[location.pathname]}
          items={visibleItems.map(item => ({
            key: item.path,
            label: item.label,
          }))}
        />
        <div style={{ padding: 24 }}>
          {children}
        </div>
      </AntLayout>
    </AntLayout>
  );
};
