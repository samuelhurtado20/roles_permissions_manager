import { useQuery } from "@tanstack/react-query";
import { documentsApi, rolesApi } from "../api";
import { message } from "antd";
import { Table, Button } from "antd";

export const DashboardPage = () => {
  const { data: documents, isLoading: docsLoading } = useQuery({
    queryKey: ["documents", { skip: 0, limit: 5 }],
    queryFn: () => documentsApi.list(0, 5),
  });
  const { data: roles, isLoading: rolesLoading } = useQuery({
    queryKey: ["roles"],
    queryFn: () => rolesApi.list(0, 20),
  });

  const handleProcess = async () => {
    try {
      const result = await documentsApi.process();
      message.success(`Procesamiento completado: ${result.processed} éxitos, ${result.failed} fallos`);
    } catch (error: any) {
      message.error(error.detail || "Error al procesar documentos");
    }
  };

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 24 }}>Panel de Control</h2>

      <div style={{ marginBottom: 24 }}>
        <h3>Documentos Registrados</h3>
        {docsLoading ? (
          <p>Cargando...</p>
        ) : documents && documents.records.length > 0 ? (
          <Table
            dataSource={documents.records}
            columns={[
              { title: "Nombre", dataIndex: "filename", key: "filename" },
              { title: "Tipo", dataIndex: "doc_type", key: "doc_type" },
              { title: "Nivel Egreso", dataIndex: "nivel_egreso", key: "nivel_egreso" },
              { title: "Estado", dataIndex: "status", key: "status" },
              { title: "Chunks", dataIndex: "total_chunks", key: "total_chunks" },
            ]}
          />
        ) : (
          <p>No hay documentos registrados.</p>
        )}
      </div>

      <div style={{ marginBottom: 24 }}>
        <h3>Roles Registrados</h3>
        {rolesLoading ? (
          <p>Cargando...</p>
        ) : roles && roles.length > 0 ? (
          <p>{roles.length} roles registrados</p>
        ) : (
          <p>No hay roles registrados.</p>
        )}
      </div>

      <div style={{ marginTop: 32 }}>
        <Button type="primary" onClick={handleProcess} disabled={docsLoading}>
          {docsLoading ? "Procesando..." : "Ingerir Documentos"}
        </Button>
      </div>
    </div>
  );
};
