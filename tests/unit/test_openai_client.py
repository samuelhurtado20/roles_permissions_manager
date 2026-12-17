"""Tests for the OpenAI client wrapper."""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from app.core.config import settings
from app.core.system_prompt import SYSTEM_PROMPT
from app.services.openai_client import OpenAIClient


@pytest.mark.asyncio
async def test_openai_client_initializes_without_network(monkeypatch):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-key")

    client = OpenAIClient()
    await client.client.close()


@pytest.mark.asyncio
async def test_chat_completion_uses_configured_model_and_system_prompt(monkeypatch):
    from app.services import openai_client as client_module

    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(settings, "OPENAI_MODEL", "gpt-4o-mini")
    create = AsyncMock(
        return_value=Mock(choices=[Mock(message=Mock(content="Respuesta"))])
    )
    fake_client = Mock()
    fake_client.chat.completions.create = create
    monkeypatch.setattr(client_module, "AsyncOpenAI", lambda **kwargs: fake_client)
    original_prompt = (
        Path(__file__).resolve().parents[2] / "docs" / "system_prompt"
    ).read_text(encoding="utf-8").strip()
    assert SYSTEM_PROMPT == original_prompt

    answer = await OpenAIClient().generate_chat_completion("¿Qué debo hacer?")

    assert answer == "Respuesta"
    create.assert_awaited_once_with(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": original_prompt.replace(
                    "{{contexto_recuperado}}",
                    "No hay fragmentos recuperados disponibles.",
                ),
            },
            {"role": "user", "content": "¿Qué debo hacer?"},
        ],
        max_tokens=1000,
    )
