import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { PlusOutlined } from "@ant-design/icons";
import { usersApi } from "../api";
import { Button, Empty, Typography } from "antd";
import type { User, UserCreate } from "../types";

export const UsersPage = () => {
  const navigate = useNavigate();
  const { data: users, isLoading } = useQuery({
    queryKey: ["users"],
    queryFn: () => usersApi.list(0, 50),
  });

  return (
    <div className="page-stack">
      <div className="section-heading">
        <div>
          <Typography.Title level={4}>Directorio de usuarios</Typography.Title>
          <Typography.Text type="secondary">
            Administra las cuentas con acceso a la plataforma.
          </Typography.Text>
        </div>
        <Button
          icon={<PlusOutlined />}
          onClick={() => navigate("/users/create")}
          type="primary"
        >
          Crear usuario
        </Button>
      </div>

      {isLoading ? (
        <p>Cargando usuarios...</p>
      ) : users && users.length > 0 ? (
        <div style={{ border: "1px solid #e2e8f0", borderRadius: 8, padding: 16 }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid #e2e8f0", textAlign: "left" }}>
                <th style={{ padding: 8 }}>Nombre</th>
                <th style={{ padding: 8 }}>Email</th>
                <th style={{ padding: 8 }}>Activo</th>
              </tr>
            </thead>
            <tbody>
              {users.map((user: User) => (
                <tr key={user.id} style={{ borderBottom: "1px solid #f1f5f9" }}>
                  <td style={{ padding: 8 }}>{user.name}</td>
                  <td style={{ padding: 8 }}>{user.email}</td>
                  <td style={{ padding: 8 }}>
                    {user.is_active ? <span style={{ color: "#059669" }}>Activo</span> : <span style={{ color: "#ef4444" }}>Inactivo</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <Empty description="No hay usuarios para mostrar" />
      )}
    </div>
  );
};
