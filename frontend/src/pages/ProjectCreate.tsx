import { useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { Button, Card, Form, Input, message, Space, Typography } from "antd";
import { projectsApi } from "../api";
import { z } from "zod";
import { createProjectSchema } from "../validation/schemas";
import type { ProjectCreate } from "../types";

export const ProjectCreatePage = () => {
  const navigate = useNavigate();
  const [form] = Form.useForm();
  const { mutateAsync: createProject, isPending } = useMutation({
    mutationFn: (data: ProjectCreate) => projectsApi.create(data),
  });

  const onFinish = async (values: z.infer<typeof createProjectSchema>) => {
    try {
      const validated = createProjectSchema.parse(values);
      await createProject(validated);
      message.success("Proyecto creado correctamente");
      navigate("/projects");
    } catch (error: any) {
      message.error(error.detail || "Error al crear proyecto");
    }
  };

  return (
    <div className="page-stack">
      <div className="form-page-intro">
        <Typography.Title level={4}>Crear proyecto</Typography.Title>
        <Typography.Text type="secondary">
          Crea un espacio para organizar usuarios, documentos y conversaciones.
        </Typography.Text>
      </div>
      <Card className="form-card" variant="borderless">
      <Form form={form} layout="vertical" onFinish={onFinish}>
        <Form.Item
          label="Nombre del proyecto"
          name="name"
          rules={[{ required: true, message: "El nombre es requerido" }]}
        >
          <Input placeholder="ej. proyecto_ubv" />
        </Form.Item>
        <Form.Item label="Descripción" name="description">
          <Input.TextArea placeholder="Descripción del proyecto" />
        </Form.Item>
        <Form.Item>
          <Space>
            <Button loading={isPending} type="primary" htmlType="submit">
              Crear proyecto
            </Button>
            <Button onClick={() => navigate("/projects")}>Cancelar</Button>
          </Space>
        </Form.Item>
      </Form>
      </Card>
    </div>
  );
};
