import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { documentsApi } from "../api";
import { message } from "antd";
import { Input, Button } from "antd";
import type { Document } from "../types";

export const DocumentsPage = () => {
  const [query, setQuery] = useState("");
  const { data: documents, isLoading } = useQuery(
    ["documents", query],
    () => documentsApi.list(0, 50)
  );
  const { mutateAsync: processDocs } = useMutation(
    ["documents/process"],
    () => documentsApi.process()
  );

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
      message.success("Documento eliminado");
    } catch (error: any) {
      message.error(error.detail || "Error al eliminar");
    }
  };

  const filteredRecords = documents?.records?.filter(doc =>
    doc.filename.toLowerCase().includes(query.toLowerCase())
  ) || [];

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 16 }}>Documentos</h2>
      <div style={{ marginBottom: 16, display: "flex", gap: 8, alignItems: "center" }}>
        <Input
          placeholder="Buscar documentos..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          style={{ width: 300 }}
        />
        <Button type="primary" onClick={handleProcess} disabled={isLoading}>
          {isLoading ? "Procesando..." : "Ingerir Documentos"}
        </Button>
      </div>

      {isLoading ? (
        <p>Cargando documentos...</p>
      ) : filteredRecords.length > 0 ? (
        <div style={{ border: "1px solid #e2e8f0", borderRadius: 8, padding: 16 }}>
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
                    <Button size="small" onClick={() => handleDelete(doc.id)} danger>
                      Eliminar
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p style={{ color: "#64748b" }}>No se encontraron documentos.</p>
      )}
    </div>
  );
};
