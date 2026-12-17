import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { PlusOutlined } from "@ant-design/icons";
import { Button, Empty, Typography } from "antd";
import { rolesApi } from "../api";
import type { Role } from "../types";

export const RolesPage = () => {
  const navigate = useNavigate();
  const { data: roles, isLoading } = useQuery({
    queryKey: ["roles"],
    queryFn: () => rolesApi.list(0, 50),
  });

  return (
    <div className="page-stack">
      <div className="section-heading">
        <div>
          <Typography.Title level={4}>Roles y perfiles</Typography.Title>
          <Typography.Text type="secondary">
            Consulta los perfiles y el estado de cada uno.
          </Typography.Text>
        </div>
        <Button
          icon={<PlusOutlined />}
          onClick={() => navigate("/roles/create")}
          type="primary"
        >
          Crear rol
        </Button>
      </div>

      {isLoading ? (
        <p>Cargando roles...</p>
      ) : roles && roles.length > 0 ? (
        <div style={{ border: "1px solid #e2e8f0", borderRadius: 8, padding: 16 }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid #e2e8f0", textAlign: "left" }}>
                <th style={{ padding: 8 }}>Nombre</th>
                <th style={{ padding: 8 }}>Descripción</th>
                <th style={{ padding: 8 }}>Activo</th>
              </tr>
            </thead>
            <tbody>
              {roles.map((role: Role) => (
                <tr key={role.id} style={{ borderBottom: "1px solid #f1f5f9" }}>
                  <td style={{ padding: 8 }}>{role.name}</td>
                  <td style={{ padding: 8 }}>{role.description || "-"}</td>
                  <td style={{ padding: 8 }}>
                    {role.is_active ? <span style={{ color: "#059669" }}>Activo</span> : <span style={{ color: "#ef4444" }}>Inactivo</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <Empty description="No hay roles para mostrar" />
      )}
    </div>
  );
};
