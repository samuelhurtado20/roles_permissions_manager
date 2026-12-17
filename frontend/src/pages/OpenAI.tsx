import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { openaiApi } from "../api";
import { useAuth } from "../hooks/useAuth";
import { Button, Card, Input, message, Typography } from "antd";
import type { PromptResponse } from "../types";

export const OpenAIPage = () => {
  const { user } = useAuth();
  const [prompt, setPrompt] = useState("");
  const [response, setResponse] = useState<PromptResponse | null>(null);

  const { mutateAsync: generate, isPending } = useMutation({
    mutationFn: (value: string) => openaiApi.generate({ prompt: value }),
  });

  const handleGenerate = async () => {
    if (!prompt.trim()) {
      message.warning("Ingresa un prompt");
      return;
    }

    try {
      const result = await generate(prompt);
      setResponse(result);
      setPrompt("");
      message.success("Respuesta generada");
    } catch (error: any) {
      message.error(error.detail || "Error al generar respuesta");
    }
  };

  return (
    <div className="page-stack">
      <div className="section-heading">
        <div>
          <Typography.Title level={4}>Generación con OpenAI</Typography.Title>
          <Typography.Text type="secondary">
            Envía una instrucción y revisa la respuesta generada.
          </Typography.Text>
        </div>
        {user && <Typography.Text type="secondary">Sesión: {user.name}</Typography.Text>}
      </div>
      <Card className="form-card" variant="borderless">
        <div className="openai-composer">
          <Input.TextArea
            autoSize={{ minRows: 4, maxRows: 8 }}
            maxLength={4000}
            onChange={(event) => setPrompt(event.target.value)}
            placeholder="Escribe tu instrucción..."
            value={prompt}
          />
          <div className="openai-actions">
            <Typography.Text type="secondary">{prompt.length}/4000</Typography.Text>
            <Button
              disabled={!prompt.trim()}
              loading={isPending}
              onClick={() => void handleGenerate()}
              type="primary"
            >
              Generar respuesta
            </Button>
          </div>
        </div>
      </Card>
      {response && (
        <Card className="answer-card" title="Respuesta del asistente">
          <Typography.Paragraph>{response.response}</Typography.Paragraph>
          <Typography.Text type="secondary">Modelo: {response.model}</Typography.Text>
        </Card>
      )}
    </div>
  );
};
