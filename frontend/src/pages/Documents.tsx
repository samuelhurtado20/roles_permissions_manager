import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { documentsApi } from "../api";
import { Button, Card, Empty, Input, message, Typography } from "antd";
import { DeleteOutlined, FileAddOutlined } from "@ant-design/icons";
import type { Document } from "../types";

export const DocumentsPage = () => {
  const [query, setQuery] = useState("");
  const queryClient = useQueryClient();
  const { data: documents, isLoading } = useQuery({
    queryKey: ["documents"],
    queryFn: () => documentsApi.list(0, 50),
  });
  const { mutateAsync: processDocs, isPending: isProcessing } = useMutation({
    mutationFn: documentsApi.process,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["documents"] }),
  });

  const handleProcess = async () => {
    try {
      const result = await processDocs();
      message.success(`Procesado: ${result.processed} éxitos, ${result.failed} fallos`);
    } catch (error: any) {
      message.error(error.detail || "Error al procesar");
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await documentsApi.delete(id);
      await queryClient.invalidateQueries({ queryKey: ["documents"] });
      message.success("Documento eliminado");
    } catch (error: any) {
      message.error(error.detail || "Error al eliminar");
    }
  };

  const filteredRecords = documents?.records?.filter(doc =>
    doc.filename.toLowerCase().includes(query.toLowerCase())
  ) || [];

  return (
    <div className="page-stack">
      <div className="section-heading">
        <div>
          <Typography.Title level={4}>Biblioteca de documentos</Typography.Title>
          <Typography.Text type="secondary">
            Busca, consulta e ingresa documentos al repositorio institucional.
          </Typography.Text>
        </div>
        <Button
          icon={<FileAddOutlined />}
          loading={isProcessing}
          onClick={() => void handleProcess()}
          type="primary"
        >
          Ingresar documentos
        </Button>
      </div>
      <div className="document-toolbar">
        <Input
          placeholder="Buscar documentos..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      {isLoading ? (
        <p>Cargando documentos...</p>
      ) : filteredRecords.length > 0 ? (
        <Card className="table-card" variant="borderless">
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid #e2e8f0", textAlign: "left" }}>
                <th style={{ padding: 8 }}>{"Nombre"}</th>
                <th style={{ padding: 8 }}>{"Tipo"}</th>
                <th style={{ padding: 8 }}>{"Nivel Egreso"}</th>
                <th style={{ padding: 8 }}>{"Estado"}</th>
                <th style={{ padding: 8 }}>{"Chunks"}</th>
                <th style={{ padding: 8 }}>{"Acciones"}</th>
              </tr>
            </thead>
            <tbody>
              {filteredRecords.map((doc: Document) => (
                <tr key={doc.id} style={{ borderBottom: "1px solid #f1f5f9" }}>
                  <td style={{ padding: 8 }}>{doc.filename}</td>
                  <td style={{ padding: 8 }}>{doc.doc_type}</td>
                  <td style={{ padding: 8 }}>{doc.nivel_egreso}</td>
                  <td style={{ padding: 8 }}>{doc.status}</td>
                  <td style={{ padding: 8 }}>{doc.total_chunks}</td>
                  <td style={{ padding: 8 }}>
                    <Button
                      aria-label={`Eliminar ${doc.filename}`}
                      icon={<DeleteOutlined />}
                      onClick={() => void handleDelete(doc.id)}
                      size="small"
                      danger
                    >
                      Eliminar
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      ) : (
        <Card className="table-card" variant="borderless">
          <Empty description="No se encontraron documentos" />
        </Card>
      )}
    </div>
  );
};
