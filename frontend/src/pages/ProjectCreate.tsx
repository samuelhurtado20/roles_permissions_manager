import { useMutation } from "@tanstack/react-query";
import { projectsApi } from "../api";
import { message } from "antd";
import { Form, Input, Button } from "antd";
import { z } from "zod";
import { createProjectSchema } from "../validation/schemas";
import type { ProjectCreate } from "../types";

export const ProjectCreatePage = () => {
  const [form] = Form.useForm();
  const { mutateAsync: createProject } = useMutation({
    mutationFn: (data: ProjectCreate) => projectsApi.create(data),
  });

  const onFinish = async (values: z.infer<typeof createProjectSchema>) => {
    try {
      const validated = createProjectSchema.parse(values);
      await createProject(validated);
      message.success("Proyecto creado correctamente");
    } catch (error: any) {
      message.error(error.detail || "Error al crear proyecto");
    }
  };

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 16 }}>Crear Proyecto</h2>
      <Form form={form} onFinish={onFinish} layout="vertical" style={{ maxWidth: 400 }}>
        <Form.Item
          name="name"
          rules={[{ required: true, message: "El nombre es requerido" }]}
        >
          <label>Nombre del Proyecto</label>
          <Input placeholder="ej. proyecto_ubv" />
        </Form.Item>
        <Form.Item
          name="description"
        >
          <label>Descripción</label>
          <Input.TextArea placeholder="Descripción del proyecto" />
        </Form.Item>
        <Form.Item>
          <Button type="primary" htmlType="submit">
            Crear Proyecto
          </Button>
        </Form.Item>
      </Form>
    </div>
  );
};
