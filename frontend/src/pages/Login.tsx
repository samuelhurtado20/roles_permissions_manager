import { useEffect, useRef, useState } from "react";
import { LockOutlined, MailOutlined } from "@ant-design/icons";
import { useAuth } from "../hooks/useAuth";
import {
  Button,
  Card,
  Form,
  Input,
  message,
  Typography,
  type InputRef,
} from "antd";
import { loginSchema } from "../validation/schemas";
import { useNavigate } from "react-router-dom";
import { z } from "zod";

export const LoginPage = () => {
  const [form] = Form.useForm();
  const { login, user } = useAuth();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const passwordRef = useRef<InputRef>(null);
  const navigate = useNavigate();

  useEffect(() => {
    if (user) {
      navigate("/dashboard", { replace: true });
    }
  }, [navigate, user]);

  const onFinish = async (values: z.infer<typeof loginSchema>) => {
    setIsSubmitting(true);
    try {
      const validated = loginSchema.parse(values);
      await login(validated.email, validated.password);
    } catch (error: unknown) {
      message.error(error instanceof Error ? error.message : "Error inesperado");
      passwordRef.current?.focus();
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <main className="login-page">
      <Card className="login-card" variant="borderless">
        <div className="login-brand">
          <span className="login-brand-mark">U</span>
          <span>UBV <strong>Chatbot</strong></span>
        </div>
        <Typography.Title className="login-title" level={2}>
          Bienvenido
        </Typography.Title>
        <Typography.Paragraph className="login-description">
          Accede al espacio de apoyo académico de la Universidad Bolivariana de Venezuela.
        </Typography.Paragraph>
        <Form form={form} layout="vertical" onFinish={onFinish}>
          <Form.Item
            label="Correo electrónico"
            name="email"
            rules={[
              { required: true, message: "Ingresa tu correo electrónico" },
              { type: "email", message: "Ingresa un correo válido" },
            ]}
          >
            <Input
              autoComplete="email"
              prefix={<MailOutlined />}
              placeholder="nombre@correo.com"
              size="large"
            />
          </Form.Item>
          <Form.Item
            label="Contraseña"
            name="password"
            rules={[{ required: true, message: "Ingresa tu contraseña" }]}
          >
            <Input.Password
              autoComplete="current-password"
              prefix={<LockOutlined />}
              placeholder="Tu contraseña"
              ref={passwordRef}
              size="large"
            />
          </Form.Item>
          <Button
            block
            className="login-submit"
            htmlType="submit"
            loading={isSubmitting}
            size="large"
            type="primary"
          >
            Iniciar sesión
          </Button>
        </Form>
        <Typography.Text className="login-help">
          ¿Necesitas acceso? Contacta al administrador del sistema.
        </Typography.Text>
      </Card>
    </main>
  );
};
