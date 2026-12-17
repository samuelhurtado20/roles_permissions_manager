import { Routes, Route, Navigate } from "react-router-dom";
import { Spin } from "antd";
import { useAuth } from "./hooks/useAuth";
import { LoginPage } from "./pages/Login";
import { DashboardPage } from "./pages/Dashboard";
import { ChatPage } from "./pages/Chat";
import { DocumentsPage } from "./pages/Documents";
import { UsersPage } from "./pages/Users";
import { UserCreatePage } from "./pages/UserCreate";
import { RolesPage } from "./pages/Roles";
import { RoleCreatePage } from "./pages/RoleCreate";
import { PermissionsPage } from "./pages/Permissions";
import { PermissionCreatePage } from "./pages/PermissionCreate";
import { ProjectsPage } from "./pages/Projects";
import { ProjectCreatePage } from "./pages/ProjectCreate";
import { OpenAIPage } from "./pages/OpenAI";
import { Layout } from "./components/Layout";
import type { RoleName } from "./types";

const Protected = ({ children }: { children: React.ReactNode }) => {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) {
    return <div className="route-loading"><Spin size="large" /></div>;
  }
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

const RoleGuard = ({
  allowedRoles,
  children,
}: {
  allowedRoles: RoleName[];
  children: React.ReactNode;
}) => {
  const { role, isLoading } = useAuth();
  if (isLoading) {
    return <div className="route-loading"><Spin size="large" /></div>;
  }
  if (!role) return <Navigate to="/login" replace />;
  if (!allowedRoles.includes(role)) return <Navigate to="/dashboard" replace />;
  return <>{children}</>;
};

const PrivatePage = ({
  allowedRoles,
  children,
}: {
  allowedRoles?: RoleName[];
  children: React.ReactNode;
}) => (
  <Protected>
    <RoleGuard
      allowedRoles={allowedRoles ?? ["admin", "student", "reader"]}
    >
      <Layout>{children}</Layout>
    </RoleGuard>
  </Protected>
);

export default function App() {
  const { isLoading } = useAuth();

  if (isLoading) {
    return <div className="route-loading"><Spin size="large" /></div>;
  }

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="/dashboard" element={<PrivatePage><DashboardPage /></PrivatePage>} />
      <Route path="/chat" element={<PrivatePage allowedRoles={["admin", "student"]}><ChatPage /></PrivatePage>} />
      <Route path="/documents" element={<PrivatePage><DocumentsPage /></PrivatePage>} />
      <Route path="/users" element={<PrivatePage allowedRoles={["admin"]}><UsersPage /></PrivatePage>} />
      <Route path="/users/create" element={<PrivatePage allowedRoles={["admin"]}><UserCreatePage /></PrivatePage>} />
      <Route path="/roles" element={<PrivatePage allowedRoles={["admin", "reader"]}><RolesPage /></PrivatePage>} />
      <Route path="/roles/create" element={<PrivatePage allowedRoles={["admin"]}><RoleCreatePage /></PrivatePage>} />
      <Route path="/permissions" element={<PrivatePage allowedRoles={["admin", "reader"]}><PermissionsPage /></PrivatePage>} />
      <Route path="/permissions/create" element={<PrivatePage allowedRoles={["admin"]}><PermissionCreatePage /></PrivatePage>} />
      <Route path="/projects" element={<PrivatePage allowedRoles={["admin"]}><ProjectsPage /></PrivatePage>} />
      <Route path="/projects/create" element={<PrivatePage allowedRoles={["admin"]}><ProjectCreatePage /></PrivatePage>} />
      <Route path="/openai" element={<PrivatePage allowedRoles={["admin", "student"]}><OpenAIPage /></PrivatePage>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
