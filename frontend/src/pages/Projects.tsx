import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { PlusOutlined } from "@ant-design/icons";
import { Button, Empty, Typography } from "antd";
import { projectsApi } from "../api";
import type { Project } from "../types";

export const ProjectsPage = () => {
  const navigate = useNavigate();
  const { data: projects, isLoading } = useQuery({
    queryKey: ["projects"],
    queryFn: projectsApi.list,
  });

  return (
    <div className="page-stack">
      <div className="section-heading">
        <div>
          <Typography.Title level={4}>Proyectos</Typography.Title>
          <Typography.Text type="secondary">
            Organiza la información académica por proyecto.
          </Typography.Text>
        </div>
        <Button
          icon={<PlusOutlined />}
          onClick={() => navigate("/projects/create")}
          type="primary"
        >
          Crear proyecto
        </Button>
      </div>

      {isLoading ? (
        <p>Cargando proyectos...</p>
      ) : projects && projects.length > 0 ? (
        <div style={{ border: "1px solid #e2e8f0", borderRadius: 8, padding: 16 }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid #e2e8f0", textAlign: "left" }}>
                <th style={{ padding: 8 }}>Nombre</th>
                <th style={{ padding: 8 }}>Descripción</th>
              </tr>
            </thead>
            <tbody>
              {projects.map((project: Project) => (
                <tr key={project.id} style={{ borderBottom: "1px solid #f1f5f9" }}>
                  <td style={{ padding: 8 }}>{project.name}</td>
                  <td style={{ padding: 8 }}>{project.description || "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <Empty description="No hay proyectos para mostrar" />
      )}
    </div>
  );
};
