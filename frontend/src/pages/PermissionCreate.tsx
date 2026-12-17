import { useMutation } from "@tanstack/react-query";
import { useApi } from "../api";
import { message } from "antd";
import { Form, Input, Button } from "antd";
import { z } from "zod";
import { createPermissionSchema } from "../validation/schemas";
import type { PermissionCreate } from "../types";

export const PermissionCreatePage = () => {
  const [form] = Form.useForm();
  const { mutateAsync: createPermission } = useMutation(
    ["permissions/create"],
    (data: PermissionCreate) => useApi.permissionsApi.create(data)
  );

  const onFinish = async (values: z.infer<typeof createPermissionSchema>) => {
    try {
      const validated = createPermissionSchema.parse(values);
      await createPermission(validated);
      message.success("Permiso creado correctamente");
    } catch (error: any) {
      message.error(error.detail || "Error al crear permiso");
    }
  };

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 16 }}>Crear Permiso</h2>
      <Form form={form} onFinish={onFinish} layout="vertical" style={{ maxWidth: 400 }}>
        <Form.Item
          name="name"
          rules={[{ required: true, message: "El nombre es requerido" }]}
        >
          <label>Nombre</label>
          <Input placeholder="ej. users:read" />
        </Form.Item>
        <Form.Item
          name="category"
          rules={[{ required: true, message: "La categoría es requerida" }]}
        >
          <label>Categoría</label>
          <Input placeholder="ej. users" />
        </Form.Item>
        <Form.Item
          name="description"
        >
          <label>Descripción</label>
          <Input.TextArea placeholder="Descripción del permiso" />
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
            Crear Permiso
          </Button>
        </Form.Item>
      </Form>
    </div>
  );
};
