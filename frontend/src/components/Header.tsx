import { useAuth } from "../hooks/useAuth";
import { RoleBadge } from "./RoleBadge";
import { clearAuth } from "../utils/auth";

export const Header = () => {
  const { user, role, logout } = useAuth();

  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: 16, borderBottom: "1px solid #e2e8f0" }}>
      <div>
        <h3 style={{ margin: 0, fontSize: 18 }}>UBV Chatbot</h3>
        <p style={{ margin: 0, fontSize: 12, color: "#64748b" }}>{user?.email}</p>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <RoleBadge role={role} />
        <button
          onClick={() => {
            logout();
          }}
          style={{ cursor: "pointer", padding: "4px 8px", borderRadius: 4 }}
        >
          Cerrar sesión
        </button>
      </div>
    </div>
  );
};
