import { useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { Checkbox, Button, Card, Form, Input, message, Space, Typography } from "antd";
import { usersApi } from "../api";
import { z } from "zod";
import { createUserSchema } from "../validation/schemas";
import type { UserCreate } from "../types";

export const UserCreatePage = () => {
  const navigate = useNavigate();
  const [form] = Form.useForm();
  const { mutateAsync: createUser, isPending } = useMutation({
    mutationFn: (data: UserCreate) => usersApi.create(data),
  });

  const onFinish = async (values: z.infer<typeof createUserSchema>) => {
    try {
      const validated = createUserSchema.parse(values);
      await createUser(validated);
      message.success("Usuario creado correctamente");
      navigate("/users");
    } catch (error: any) {
      message.error(error.detail || "Error al crear usuario");
    }
  };

  return (
    <div className="page-stack">
      <div className="form-page-intro">
        <Typography.Title level={4}>Crear usuario</Typography.Title>
        <Typography.Text type="secondary">
          Agrega una cuenta para que pueda acceder al espacio académico.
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
          label="Correo electrónico"
          name="email"
          rules={[{ required: true, message: "El email es requerido" }, { type: "email", message: "Email inválido" }]}
        >
          <Input placeholder="correo@test.local" />
        </Form.Item>
        <Form.Item
          label="Nombre completo"
          name="name"
          rules={[{ required: true, message: "El nombre es requerido" }]}
        >
          <Input placeholder="Nombre completo" />
        </Form.Item>
        <Form.Item
          label="Contraseña"
          name="password"
          rules={[{ required: true, min: 8, message: "Mínimo 8 caracteres" }]}
        >
          <Input.Password />
        </Form.Item>
        <Form.Item name="is_active" valuePropName="checked">
          <Checkbox>Cuenta activa</Checkbox>
        </Form.Item>
        <Form.Item>
          <Space>
            <Button loading={isPending} type="primary" htmlType="submit">
              Crear usuario
            </Button>
            <Button onClick={() => navigate("/users")}>Cancelar</Button>
          </Space>
        </Form.Item>
      </Form>
      </Card>
    </div>
  );
};
