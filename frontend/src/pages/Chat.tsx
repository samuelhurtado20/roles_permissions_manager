import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { chatApi } from "../api";
import { Button, Card, Empty, Input, message, Typography } from "antd";
import type { ChatResponse } from "../types";

export const ChatPage = () => {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatResponse[]>([]);

  const { data: history, isLoading: historyLoading } = useQuery({
    queryKey: ["chat/history", { skip: 0, limit: 20 }],
    queryFn: () => chatApi.history(0, 20),
  });

  const { mutateAsync: submitChat, isPending } = useMutation({
    mutationFn: (value: string) => chatApi.submit({ question: value }),
  });

  const handleSend = async () => {
    if (!question.trim()) return;

    const submittedQuestion = question.trim();
    const messageId = Date.now().toString();
    const tempMessage: ChatResponse = {
      id: messageId,
      question: submittedQuestion,
      answer: "Procesando...",
      source_type: "openai_api",
      similarity_score: null,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempMessage]);
    setQuestion("");

    try {
      const response = await submitChat(submittedQuestion);
      setMessages((previous) =>
        previous.map((item) =>
          item.id === messageId
            ? {
                ...item,
                answer: response.answer,
                source_type: response.source_type || item.source_type,
                similarity_score: response.similarity_score,
              }
            : item
        )
      );
    } catch (error: any) {
      message.error(error.detail || "Error al enviar mensaje");
      setMessages((previous) =>
        previous.map((item) =>
          item.id === messageId
            ? { ...item, answer: "Error. Por favor intenta nuevamente." }
            : item
        )
      );
    }
  };

  return (
    <div className="page-stack">
      <div className="section-heading">
        <div>
          <Typography.Title level={4}>Asistente académico</Typography.Title>
          <Typography.Text type="secondary">
            Haz preguntas sobre la documentación institucional de la UBV.
          </Typography.Text>
        </div>
      </div>
      <Card className="chat-card" variant="borderless">
        <div aria-live="polite" className="chat-conversation">
          {messages.length === 0 ? (
            <Empty
              description="Escribe una pregunta para iniciar la conversación"
              image={Empty.PRESENTED_IMAGE_SIMPLE}
            />
          ) : (
            messages.map((msg) => (
              <article className="chat-exchange" key={msg.id}>
                <div className="chat-question">
                  <span className="chat-speaker">TÚ</span>
                  <p>{msg.question}</p>
                </div>
                <div className="chat-answer">
                  <span className="chat-speaker">ASISTENTE UBV</span>
                  <p>{msg.answer || "Procesando..."}</p>
                </div>
              </article>
            ))
          )}
          {historyLoading && (
            <Typography.Text className="chat-history-status" type="secondary">
              Cargando historial...
            </Typography.Text>
          )}
        </div>
        <div className="chat-composer">
          <Input.TextArea
            autoSize={{ minRows: 2, maxRows: 5 }}
            onChange={(event) => setQuestion(event.target.value)}
            onPressEnter={(event) => {
              if (!event.shiftKey) {
                event.preventDefault();
                void handleSend();
              }
            }}
            placeholder="Escribe tu pregunta..."
            value={question}
          />
          <Button
            disabled={!question.trim()}
            loading={isPending}
            onClick={() => void handleSend()}
            type="primary"
          >
            Enviar
          </Button>
        </div>
        <Typography.Text className="chat-history-status" type="secondary">
          {history?.records.length ?? 0} mensajes guardados · Enter para enviar, Shift+Enter para nueva línea
        </Typography.Text>
      </Card>
    </div>
  );
};
