import { useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { Checkbox, Button, Card, Form, Input, message, Space, Typography } from "antd";
import { rolesApi } from "../api";
import { z } from "zod";
import { createRoleSchema } from "../validation/schemas";
import type { RoleCreate } from "../types";

export const RoleCreatePage = () => {
  const navigate = useNavigate();
  const [form] = Form.useForm();
  const { mutateAsync: createRole, isPending } = useMutation({
    mutationFn: (data: RoleCreate) => rolesApi.create(data),
  });

  const onFinish = async (values: z.infer<typeof createRoleSchema>) => {
    try {
      const validated = createRoleSchema.parse(values);
      await createRole(validated);
      message.success("Rol creado correctamente");
      navigate("/roles");
    } catch (error: any) {
      message.error(error.detail || "Error al crear rol");
    }
  };

  return (
    <div className="page-stack">
      <div className="form-page-intro">
        <Typography.Title level={4}>Crear rol</Typography.Title>
        <Typography.Text type="secondary">
          Define un perfil para organizar los permisos del sistema.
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
          label="Nombre del rol"
          name="name"
          rules={[{ required: true, message: "El nombre es requerido" }]}
        >
          <Input placeholder="ej. admin, student, reader" />
        </Form.Item>
        <Form.Item label="Descripción" name="description">
          <Input.TextArea placeholder="Descripción del rol" />
        </Form.Item>
        <Form.Item name="is_active" valuePropName="checked">
          <Checkbox>Rol activo</Checkbox>
        </Form.Item>
        <Form.Item>
          <Space>
            <Button loading={isPending} type="primary" htmlType="submit">
              Crear rol
            </Button>
            <Button onClick={() => navigate("/roles")}>Cancelar</Button>
          </Space>
        </Form.Item>
      </Form>
      </Card>
    </div>
  );
};
