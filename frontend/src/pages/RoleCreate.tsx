import { useMutation } from "@tanstack/react-query";
import { useApi } from "../api";
import { message } from "antd";
import { Form, Input, Button } from "antd";
import { z } from "zod";
import { createRoleSchema } from "../validation/schemas";
import type { RoleCreate } from "../types";

export const RoleCreatePage = () => {
  const [form] = Form.useForm();
  const { mutateAsync: createRole } = useMutation(
    ["roles/create"],
    (data: RoleCreate) => useApi.rolesApi.create(data)
  );

  const onFinish = async (values: z.infer<typeof createRoleSchema>) => {
    try {
      const validated = createRoleSchema.parse(values);
      await createRole(validated);
      message.success("Rol creado correctamente");
    } catch (error: any) {
      message.error(error.detail || "Error al crear rol");
    }
  };

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 16 }}>Crear Rol</h2>
      <Form form={form} onFinish={onFinish} layout="vertical" style={{ maxWidth: 400 }}>
        <Form.Item
          name="name"
          rules={[{ required: true, message: "El nombre es requerido" }]}
        >
          <label>Nombre del Rol</label>
          <Input placeholder="ej. admin, student, reader" />
        </Form.Item>
        <Form.Item
          name="description"
        >
          <label>Descripción</label>
          <Input.TextArea placeholder="Descripción del rol" />
        </Form.Item>
        <Form.Item
          name="is_active"
          valuePropName="checked"
        >
          <label>Activo</label>
          <input type="checkbox" defaultChecked />
        </Form.Item>
        <Form.Item>
          <Button type="primary" htmlType="submit">
            Crear Rol
          </Button>
        </Form.Item>
      </Form>
    </div>
  );
};
