import { Routes, Route, Navigate } from "react-router-dom";
import { Box } from "antd";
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

// Simple protected route wrapper that checks auth
const Protected = ({ children }: { children: React.ReactNode }) => {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return null;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

// Route guard by role
const RoleGuard = ({ allowedRoles, children }: { allowedRoles: string[]; children: React.ReactNode }) => {
  const { role } = useAuth();
  if (!role) return null;
  if (!allowedRoles.includes(role)) return <Navigate to="/dashboard" replace />;
  return <>{children}</>;
};

export default function App() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <Box style={{ display: "flex", justifyContent: "center", padding: 50 }}>
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </Box>
    );
  }

  return (
    <Routes>
      {/* Public routes */}
      <Route path="/login" element={<LoginPage />} />

      {/* Protected routes - require auth */}
      <Route path="/" element={
        <Protected>
          <Layout>
            <Navigate to="/dashboard" replace />
          </Layout>
        </Protected>
      } />
      <Route path="/dashboard" element={
        <Protected>
          <Layout>
            <DashboardPage />
          </Layout>
        </Protected>
      } />
      <Route path="/chat" element={
        <Protected>
          <Layout>
            <ChatPage />
          </Layout>
        </Protected>
      } />
      <Route path="/documents" element={
        <Protected>
          <Layout>
            <DocumentsPage />
          </Layout>
        </Protected>
      } />
      <Route path="/users" element={
        <Protected>
          <Layout>
            <UsersPage />
          </Layout>
        </Protected>
      } />
      <Route path="/users/create" element={
        <Protected>
          <Layout>
            <UserCreatePage />
          </Layout>
        </Protected>
      } />
      <Route path="/roles" element={
        <Protected>
          <Layout>
            <RolesPage />
          </Layout>
        </Protected>
      } />
      <Route path="/roles/create" element={
        <Protected>
          <Layout>
            <RoleCreatePage />
          </Layout>
        </Protected>
      } />
      <Route path="/permissions" element={
        <Protected>
          <Layout>
            <PermissionsPage />
          </Layout>
        </Protected>
      } />
      <Route path="/permissions/create" element={
        <Protected>
          <Layout>
            <PermissionCreatePage />
          </Layout>
        </Protected>
      } />
      <Route path="/projects" element={
        <Protected>
          <Layout>
            <ProjectsPage />
          </Layout>
        </Protected>
      } />
      <Route path="/projects/create" element={
        <Protected>
          <Layout>
            <ProjectCreatePage />
          </Layout>
        </Protected>
      } />
      <Route path="/openai" element={
        <Protected>
          <Layout>
            <OpenAIPage />
          </Layout>
        </Protected>
      } />
    </Routes>
  );
}
