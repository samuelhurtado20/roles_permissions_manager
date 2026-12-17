import { useState, useRef } from "react";
import { useAuth } from "../hooks/useAuth";
import { Form, Input, Button, message } from "antd";
import { loginSchema } from "../validation/schemas";
import { z } from "zod";

export const LoginPage = () => {
  const [form] = Form.useForm();
  const { login, user, isLoading } = useAuth();
  const passwordRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (user) {
      // Already logged in, redirect to dashboard
      window.location.href = "/dashboard";
    }
  }, [user]);

  const onFinish = async (values: z.infer<typeof loginSchema>) => {
    try {
      const validated = loginSchema.parse(values);
      const result = await login(validated.email, validated.password);
      if (!result.success) {
        message.error(result.error || "Error de autenticación");
        if (passwordRef.current) passwordRef.current.focus();
      }
    } catch (error: any) {
      message.error(error.detail || "Error inesperado");
    }
  };

  return (
    <Form
      form={form}
      onFinish={onFinish}
      initialValues={{ email: "samuelhurtado20@gmail.com", password: "admin123" }}
      style={{ maxWidth: 400, margin: "0 auto", padding: 40 }}
    >
      <Form.Item label="Correo Electrónico">
        <Input
          ref={passwordRef}
          type="email"
          placeholder="correo@test.local"
          autoComplete="email"
        />
      </Form.Item>
      <Form.Item label="Contraseña">
        <Input
          ref={passwordRef}
          type="password"
          placeholder="Contraseña"
          autoComplete="current-password"
        />
      </Form.Item>
      <Form.Item>
        <Button type="primary" htmlType="submit" loading={isLoading}>
          Ingresar
        </Button>
        <Button
          type="link"
          style={{ marginLeft: 8, cursor: "pointer" }}
          onClick={() => window.location.href = "/"}
        >
          Registrarse (simulado)
        </Button>
      </Form.Item>
    </Form>
  );
};
