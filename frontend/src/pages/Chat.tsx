import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { chatApi } from "../api";
import { message } from "antd";
import { Input, Button } from "antd";
import type { ChatResponse } from "../types";

export const ChatPage = () => {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatResponse[]>([]);

  const { data: history, isLoading: historyLoading } = useQuery({
    queryKey: ["chat/history", { skip: 0, limit: 20 }],
    queryFn: () => chatApi.history(0, 20),
  });

  const { mutateAsync: submitChat } = useMutation({
    mutationFn: () => chatApi.submit({ question }),
  });

  const handleSend = async () => {
    if (!question.trim()) return;

    const tempMessage: ChatResponse = {
      id: Date.now().toString(),
      question,
      answer: "Procesando...",
      source_type: "openai_api",
      similarity_score: null,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempMessage]);
    setQuestion("");

    try {
      const response = await submitChat();
      setMessages(prev => {
        const last = prev.at(-1);
        if (last) {
          last.answer = response.answer;
          last.source_type = response.source_type || last.source_type;
          last.similarity_score = response.similarity_score;
        }
        return prev;
      });
    } catch (error: any) {
      message.error(error.detail || "Error al enviar mensaje");
      setMessages(prev => {
        const last = prev.at(-1);
        if (last) {
          last.answer = "Error. Por favor intenta nuevamente.";
        }
        return prev;
      });
    }
  };

  return (
    <div style={{ padding: 24, maxHeight: "calc(100vh - 200px)", overflowY: "auto" }}>
      <h2 style={{ marginBottom: 24 }}>Chat Semántico</h2>

      {messages.length > 0 && (
        <div style={{ borderBottom: "1px solid #e2e8f0", paddingBottom: 16, marginBottom: 16 }}>
          {messages.map((msg, idx) => (
            <div key={idx} style={{ marginBottom: 12 }}>
              <strong style={{ color: "#1e293b" }}>Tú:</strong> {msg.question}
              <div style={{ marginTop: 4, color: "#64748b", fontSize: 13 }}>
                {msg.answer || "Procesando..."}
              </div>
            </div>
          ))}
        </div>
      )}

      {!historyLoading && history && history.records.length > 0 && (
        <div style={{ borderTop: "1px solid #e2e8f0", paddingTop: 16, marginTop: 16 }}>
          <p style={{ fontSize: 12, color: "#64748b", marginBottom: 8 }}>Historial reciente:</p>
          <p style={{ fontSize: 12, color: "#64748b" }}>
            {history.records.length} mensajes en historial
          </p>
        </div>
      )}

      {historyLoading && <p>Cargando historial...</p>}

      <Input
        style={{ marginTop: 16, width: "100%" }}
        placeholder="Escribe tu pregunta..."
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
      />
      <Button
        style={{ marginTop: 8 }}
        type="primary"
        onClick={handleSend}
        disabled={!question.trim() || historyLoading}
      >
        Enviar
      </Button>
    </div>
  );
};
