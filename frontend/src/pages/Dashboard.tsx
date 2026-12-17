import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRightOutlined,
  DatabaseOutlined,
  FileSearchOutlined,
  MessageOutlined,
  PlusOutlined,
  TeamOutlined,
} from "@ant-design/icons";
import { Button, Card, Col, Empty, Row, Space, Statistic, Table, Typography } from "antd";
import { documentsApi, rolesApi } from "../api";
import { useAuth } from "../hooks/useAuth";

export const DashboardPage = () => {
  const navigate = useNavigate();
  const { role, user } = useAuth();
  const { data: documents, isLoading: docsLoading } = useQuery({
    queryKey: ["documents", { skip: 0, limit: 5 }],
    queryFn: () => documentsApi.list(0, 5),
  });
  const { data: roles, isLoading: rolesLoading } = useQuery({
    queryKey: ["roles"],
    queryFn: () => rolesApi.list(0, 20),
  });

  const documentRows = documents?.records ?? [];
  const roleCount = roles?.length ?? 0;

  return (
    <div className="page-stack">
      <section className="welcome-panel">
        <div>
          <Typography.Text className="welcome-kicker">TU ESPACIO ACADÉMICO</Typography.Text>
          <Typography.Title level={2}>
            Hola{user?.name ? `, ${user.name.split(" ")[0]}` : ""}
          </Typography.Title>
          <Typography.Paragraph>
            Consulta documentos institucionales y continúa tu trabajo con el asistente UBV.
          </Typography.Paragraph>
        </div>
        <div className="welcome-actions">
          <Button
            icon={<MessageOutlined />}
            onClick={() => navigate("/chat")}
            type="primary"
          >
            Abrir asistente
          </Button>
          <Button
            icon={<FileSearchOutlined />}
            onClick={() => navigate("/documents")}
          >
            Explorar documentos
          </Button>
        </div>
      </section>

      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} xl={8}>
          <Card className="stat-card" variant="borderless">
            <Statistic
              loading={docsLoading}
              title="Documentos disponibles"
              value={documents?.total ?? documentRows.length}
              prefix={<DatabaseOutlined />}
            />
            <span className="stat-footnote">Repositorio institucional UBV</span>
          </Card>
        </Col>
        <Col xs={24} sm={12} xl={8}>
          <Card className="stat-card" variant="borderless">
            <Statistic
              loading={rolesLoading}
              title="Roles del sistema"
              value={roleCount}
              prefix={<TeamOutlined />}
            />
            <span className="stat-footnote">Acceso actual: {role ?? "sin rol"}</span>
          </Card>
        </Col>
        <Col xs={24} sm={24} xl={8}>
          <Card className="stat-card stat-action-card" variant="borderless">
            <div className="stat-action-copy">
              <span className="stat-action-icon"><MessageOutlined /></span>
              <div>
                <strong>¿Tienes una consulta?</strong>
                <span>Pregunta sobre los documentos de la UBV.</span>
              </div>
            </div>
            <Button
              icon={<ArrowRightOutlined />}
              onClick={() => navigate("/chat")}
              type="link"
            >
              Iniciar conversación
            </Button>
          </Card>
        </Col>
      </Row>

      <section className="content-section">
        <div className="section-heading">
          <div>
            <Typography.Title level={4}>Documentos recientes</Typography.Title>
            <Typography.Text type="secondary">
              Consulta el contenido disponible para las respuestas del asistente.
            </Typography.Text>
          </div>
          <Space>
            {role === "admin" && (
              <Button
                icon={<PlusOutlined />}
                onClick={() => navigate("/documents")}
              >
                Ingresar documentos
              </Button>
            )}
            <Button type="link" onClick={() => navigate("/documents")}>
              Ver todos <ArrowRightOutlined />
            </Button>
          </Space>
        </div>
        <Card className="table-card" variant="borderless">
          {documentRows.length > 0 ? (
            <Table
              columns={[
                { title: "Documento", dataIndex: "filename", key: "filename" },
                { title: "Tipo", dataIndex: "doc_type", key: "doc_type" },
                { title: "Fragmentos", dataIndex: "total_chunks", key: "total_chunks" },
                { title: "Estado", dataIndex: "status", key: "status" },
              ]}
              dataSource={documentRows}
              pagination={false}
              rowKey="id"
              size="middle"
            />
          ) : (
            <Empty
              description="Todavía no hay documentos para mostrar"
              image={Empty.PRESENTED_IMAGE_SIMPLE}
            />
          )}
        </Card>
      </section>
    </div>
  );
};
