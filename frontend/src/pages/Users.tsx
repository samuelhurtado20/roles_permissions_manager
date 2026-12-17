import { useQuery } from "@tanstack/react-query";
import { usersApi } from "../api";
import { message } from "antd";
import { Input, Button, Space, Modal } from "antd";
import type { User, UserCreate } from "../types";

export const UsersPage = () => {
  const { data: users, isLoading } = useQuery({
    queryKey: ["users"],
    queryFn: () => usersApi.list(0, 50),
  });

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 16 }}>Usuarios</h2>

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
        <p style={{ color: "#64748b" }}>No se encontraron usuarios.</p>
      )}
    </div>
  );
};
