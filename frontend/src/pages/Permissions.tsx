import { useQuery } from "@tanstack/react-query";
import { permissionsApi } from "../api";
import type { Permission } from "../types";

export const PermissionsPage = () => {
  const { data: permissions, isLoading } = useQuery({
    queryKey: ["permissions"],
    queryFn: () => permissionsApi.list(0, 50),
  });

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 16 }}>Permisos</h2>

      {isLoading ? (
        <p>Cargando permisos...</p>
      ) : permissions && permissions.length > 0 ? (
        <div style={{ border: "1px solid #e2e8f0", borderRadius: 8, padding: 16 }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid #e2e8f0", textAlign: "left" }}>
                <th style={{ padding: 8 }}>Nombre</th>
                <th style={{ padding: 8 }}>Categoría</th>
                <th style={{ padding: 8 }}>Descripción</th>
                <th style={{ padding: 8 }}>Activo</th>
              </tr>
            </thead>
            <tbody>
              {permissions.map((perm: Permission) => (
                <tr key={perm.id} style={{ borderBottom: "1px solid #f1f5f9" }}>
                  <td style={{ padding: 8 }}>{perm.name}</td>
                  <td style={{ padding: 8 }}>{perm.category}</td>
                  <td style={{ padding: 8 }}>{perm.description || "-"}</td>
                  <td style={{ padding: 8 }}>
                    {perm.is_active ? <span style={{ color: "#059669" }}>Activo</span> : <span style={{ color: "#ef4444" }}>Inactivo</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p style={{ color: "#64748b" }}>No se encontraron permisos.</p>
      )}
    </div>
  );
};
