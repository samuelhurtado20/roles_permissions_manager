import { useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { Checkbox, Button, Card, Form, Input, message, Space, Typography } from "antd";
import { permissionsApi } from "../api";
import { z } from "zod";
import { createPermissionSchema } from "../validation/schemas";
import type { PermissionCreate } from "../types";

export const PermissionCreatePage = () => {
  const navigate = useNavigate();
  const [form] = Form.useForm();
  const { mutateAsync: createPermission, isPending } = useMutation({
    mutationFn: (data: PermissionCreate) => permissionsApi.create(data),
  });

  const onFinish = async (values: z.infer<typeof createPermissionSchema>) => {
    try {
      const validated = createPermissionSchema.parse(values);
      await createPermission(validated);
      message.success("Permiso creado correctamente");
      navigate("/permissions");
    } catch (error: any) {
      message.error(error.detail || "Error al crear permiso");
    }
  };

  return (
    <div className="page-stack">
      <div className="form-page-intro">
        <Typography.Title level={4}>Crear permiso</Typography.Title>
        <Typography.Text type="secondary">
          Registra una acción que pueda asignarse a los roles.
        </Typography.Text>
      </div>
      <Card className="form-card" variant="borderless">
      <Form
        form={form}
        initialValues={{ is_active: true }}
        layout="vertical"
        onFinish={onFinish}
      >
        <Form.Item
          label="Nombre"
          name="name"
          rules={[{ required: true, message: "El nombre es requerido" }]}
        >
          <Input placeholder="ej. users:read" />
        </Form.Item>
        <Form.Item
          label="Categoría"
          name="category"
          rules={[{ required: true, message: "La categoría es requerida" }]}
        >
          <Input placeholder="ej. users" />
        </Form.Item>
        <Form.Item label="Descripción" name="description">
          <Input.TextArea placeholder="Descripción del permiso" />
        </Form.Item>
        <Form.Item name="is_active" valuePropName="checked">
          <Checkbox>Permiso activo</Checkbox>
        </Form.Item>
        <Form.Item>
          <Space>
            <Button loading={isPending} type="primary" htmlType="submit">
              Crear permiso
            </Button>
            <Button onClick={() => navigate("/permissions")}>Cancelar</Button>
          </Space>
        </Form.Item>
      </Form>
      </Card>
    </div>
  );
};
