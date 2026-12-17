import { useMutation } from "@tanstack/react-query";
import { useApi } from "../api";
import { message } from "antd";
import { Form, Input, Button } from "antd";
import { z } from "zod";
import { createUserSchema } from "../validation/schemas";
import type { UserCreate } from "../types";

export const UserCreatePage = () => {
  const [form] = Form.useForm();
  const { mutateAsync: createUser } = useMutation(
    ["users/create"],
    (data: UserCreate) => useApi.usersApi.create(data)
  );

  const onFinish = async (values: z.infer<typeof createUserSchema>) => {
    try {
      const validated = createUserSchema.parse(values);
      await createUser(validated);
      message.success("Usuario creado correctamente");
    } catch (error: any) {
      message.error(error.detail || "Error al crear usuario");
    }
  };

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 16 }}>Crear Usuario</h2>
      <Form form={form} onFinish={onFinish} layout="vertical" style={{ maxWidth: 400 }}>
        <Form.Item
          name="email"
          rules={[{ required: true, message: "El email es requerido" }, { type: "email", message: "Email inválido" }]}
        >
          <label>Correo Electrónico</label>
          <Input placeholder="correo@test.local" />
        </Form.Item>
        <Form.Item
          name="name"
          rules={[{ required: true, message: "El nombre es requerido" }]}
        >
          <label>Nombre</label>
          <Input placeholder="Nombre completo" />
        </Form.Item>
        <Form.Item
          name="password"
          rules={[{ required: true, min: 8, message: "Mínimo 8 caracteres" }]}
        >
          <label>Contraseña</label>
          <Input type="password" />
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
            Crear Usuario
          </Button>
        </Form.Item>
      </Form>
    </div>
  );
};
