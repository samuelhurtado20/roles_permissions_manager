import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { openaiApi } from "../api";
import { useAuth } from "../hooks/useAuth";
import { message } from "antd";
import { Input, Button } from "antd";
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
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 16 }}>OpenAI Completions</h2>

      {user && (
        <>
          <p style={{ marginBottom: 12 }}>Usuario: {user.name}</p>
        </>
      )}

      <div style={{ marginBottom: 16 }}>
        <Input
          placeholder="Escribe un prompt..."
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          style={{ width: "100%" }}
        />
        <Button type="primary" onClick={handleGenerate} loading={isPending}>
          {isPending ? "Generando..." : "Generar"}
        </Button>
      </div>

      {response && (
        <div style={{ border: "1px solid #e2e8f0", borderRadius: 8, padding: 16, marginTop: 24 }}>
          <p style={{ marginBottom: 8 }}>Respuesta:</p>
          <p style={{ whiteSpace: "pre-wrap" }}>{response.response}</p>
        </div>
      )}
    </div>
  );
};
