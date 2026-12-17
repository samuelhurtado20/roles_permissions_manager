import { Menu } from "antd";
import type { MenuProps } from "antd";
import {
  DatabaseOutlined,
  HomeOutlined,
  MessageOutlined,
  ProjectOutlined,
  RobotOutlined,
  SafetyCertificateOutlined,
  TeamOutlined,
  UserOutlined,
} from "@ant-design/icons";
import type { RoleName } from "../types";

interface SidebarProps {
  activePath: string;
  isOpen: boolean;
  onNavigate: (path: string) => void;
  role: RoleName | null;
}

export const Sidebar = ({
  activePath,
  isOpen,
  onNavigate,
  role,
}: SidebarProps) => {
  const isAdmin = role === "admin";
  const canChat = isAdmin || role === "student";
  const canRead = isAdmin || role === "reader";

  const items: MenuProps["items"] = [
    {
      type: "group",
      label: "ESPACIO DE TRABAJO",
      children: [
        {
          key: "/dashboard",
          icon: <HomeOutlined />,
          label: "Panel de control",
        },
        ...(canChat
          ? [{ key: "/chat", icon: <MessageOutlined />, label: "Asistente" }]
          : []),
        {
          key: "/documents",
          icon: <DatabaseOutlined />,
          label: "Documentos",
        },
        ...(canChat
          ? [{ key: "/openai", icon: <RobotOutlined />, label: "OpenAI" }]
          : []),
      ],
    },
    ...(isAdmin || canRead
      ? [
          {
            type: "group" as const,
            label: "ADMINISTRACIÓN",
            children: [
              ...(isAdmin
                ? [
                    {
                      key: "users",
                      icon: <UserOutlined />,
                      label: "Usuarios",
                      children: [
                        { key: "/users", label: "Ver usuarios" },
                        { key: "/users/create", label: "Crear usuario" },
                      ],
                    },
                  ]
                : []),
              {
                key: "roles",
                icon: <TeamOutlined />,
                label: "Roles",
                children: [
                  { key: "/roles", label: "Ver roles" },
                  ...(isAdmin
                    ? [{ key: "/roles/create", label: "Crear rol" }]
                    : []),
                ],
              },
              {
                key: "permissions",
                icon: <SafetyCertificateOutlined />,
                label: "Permisos",
                children: [
                  { key: "/permissions", label: "Ver permisos" },
                  ...(isAdmin
                    ? [{ key: "/permissions/create", label: "Crear permiso" }]
                    : []),
                ],
              },
              ...(isAdmin
                ? [
                    {
                      key: "projects",
                      icon: <ProjectOutlined />,
                      label: "Proyectos",
                      children: [
                        { key: "/projects", label: "Ver proyectos" },
                        { key: "/projects/create", label: "Crear proyecto" },
                      ],
                    },
                  ]
                : []),
            ],
          },
        ]
      : []),
  ];

  const section = activePath.split("/")[1];

  return (
    <aside className={`app-sidebar${isOpen ? " app-sidebar-open" : ""}`}>
      <button
        className="app-brand"
        type="button"
        onClick={() => onNavigate("/dashboard")}
        aria-label="Ir al panel de control"
      >
        <span className="app-brand-mark">U</span>
        <span className="app-brand-name">UBV <strong>Chatbot</strong></span>
      </button>
      <Menu
        className="app-sidebar-menu"
        mode="inline"
        theme="dark"
        selectedKeys={[activePath]}
        defaultOpenKeys={section ? [section] : []}
        items={items}
        onClick={({ key }) => {
          if (key.startsWith("/")) {
            onNavigate(key);
          }
        }}
      />
      <div className="app-sidebar-footer">
        <span className="app-status-dot" />
        <span>Asistente académico UBV</span>
      </div>
    </aside>
  );
};
