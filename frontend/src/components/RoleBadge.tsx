import { Badge } from "antd";

export const RoleBadge = ({ role }: { role: string | null }) => {
  if (!role) return null;

  const colors: Record<string, string> = {
    admin: "red",
    student: "blue",
    reader: "green",
  };

  return (
    <Badge color={colors[role] || "default"}>{role}</Badge>
  );
};
