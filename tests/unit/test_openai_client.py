"""Tests for the OpenAI client wrapper."""

import pytest

from app.core.config import settings
from app.services.openai_client import OpenAIClient


@pytest.mark.asyncio
async def test_openai_client_initializes_without_network(monkeypatch):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-key")

    client = OpenAIClient()
    await client.client.close()
