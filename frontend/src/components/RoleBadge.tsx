import { Tag } from "antd";

export const RoleBadge = ({ role }: { role: string | null }) => {
  if (!role) return null;

  const roles: Record<string, { color: string; label: string }> = {
    admin: { color: "red", label: "Administrador" },
    student: { color: "blue", label: "Estudiante" },
    reader: { color: "green", label: "Lectura" },
  };
  const currentRole = roles[role] ?? { color: "default", label: role };

  return <Tag className="role-tag" color={currentRole.color}>{currentRole.label}</Tag>;
};
