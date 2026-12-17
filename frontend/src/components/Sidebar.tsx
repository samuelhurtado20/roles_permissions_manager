import { Menu } from "antd";
import {
  DatabaseOutlined,
  HomeOutlined,
  MessageOutlined,
  UserOutlined,
  TeamOutlined,
  SafetyCertificateOutlined,
  ProjectOutlined,
  RobotOutlined,
} from "@ant-design/icons";

interface SidebarProps {
  activePath: string;
  onNavigate: (path: string) => void;
  role: string | null;
}

export const Sidebar = ({ activePath, onNavigate, role }: SidebarProps) => {
  const items = [
    { path: "/dashboard", label: "Dashboard", icon: <HomeOutlined /> },
    { path: "/chat", label: "Chat", icon: <MessageOutlined />, roles: ["admin", "student"] },
    { path: "/documents", label: "Documentos", icon: <DatabaseOutlined />, roles: ["admin", "student", "reader"] },
    { path: "/users", label: "Usuarios", icon: <UserOutlined />, roles: ["admin"] },
    { path: "/roles", label: "Roles", icon: <TeamOutlined />, roles: ["admin", "reader"] },
    { path: "/permissions", label: "Permisos", icon: <SafetyCertificateOutlined />, roles: ["admin", "reader"] },
    { path: "/projects", label: "Proyectos", icon: <ProjectOutlined />, roles: ["admin"] },
    { path: "/openai", label: "OpenAI", icon: <RobotOutlined />, roles: ["admin", "student"] },
  ];

  return (
    <Menu
      mode="inline"
      selectedKeys={[activePath]}
      onClick={({ key }) => onNavigate(key)}
      items={items
        .filter((item) => !item.roles || (role && item.roles.includes(role)))
        .map((item) => ({
          key: item.path,
          icon: item.icon,
          label: item.label,
        }))}
    />
  );
};
