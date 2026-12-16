import httpx
import time
from fastapi import HTTPException

from openai import AsyncOpenAI
from openai import APIError, APITimeoutError, AuthenticationError, RateLimitError

from app.core.config import settings
from app.services.openai_client import CircuitBreaker
from app.utils.logger import get_logger

logger = get_logger("openai_service")


class OpenAIService:
    """Service for interacting with the OpenAI API."""

    def __init__(self):
        http_client = httpx.AsyncClient()
        self.client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            http_client=http_client,
        )
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=settings.CIRCUIT_BREAKER_THRESHOLD,
            recovery_timeout=settings.CIRCUIT_BREAKER_TIMEOUT,
        )

    async def generate(self, prompt: str) -> str:
        """Generate a completion from OpenAI."""
        if not settings.OPENAI_API_KEY:
            raise HTTPException(
                status_code=503,
                detail="OpenAI API key not configured",
            )

        if not self.circuit_breaker.allow_request():
            logger.error(
                "Circuit breaker is open, rejecting request",
                extra={"endpoint": "openai/generate", "error_type": "circuit_breaker_open"},
            )
            raise HTTPException(
                status_code=503,
                detail="AI service temporarily unavailable",
            )

        start_time = time.time()
        try:
            response = await self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
            )
            self.circuit_breaker.record_success()
            return response.choices[0].message.content or ""
        except RateLimitError as exc:
            self.circuit_breaker.record_failure()
            latency_ms = round((time.time() - start_time) * 1000, 2)
            logger.error(
                "OpenAI rate limit exceeded",
                extra={
                    "endpoint": "openai/generate",
                    "error_type": "RateLimitError",
                    "latency_ms": latency_ms,
                    "error_message": str(exc)[:200],
                },
            )
            raise HTTPException(
                status_code=429,
                detail="OpenAI rate limit exceeded: insufficient quota",
            ) from exc
        except APITimeoutError as exc:
            self.circuit_breaker.record_failure()
            latency_ms = round((time.time() - start_time) * 1000, 2)
            logger.error(
                "OpenAI request timeout",
                extra={
                    "endpoint": "openai/generate",
                    "error_type": "APITimeoutError",
                    "latency_ms": latency_ms,
                    "error_message": str(exc)[:200],
                },
            )
            raise HTTPException(
                status_code=504,
                detail="OpenAI request timeout",
            ) from exc
        except AuthenticationError as exc:
            self.circuit_breaker.record_failure()
            latency_ms = round((time.time() - start_time) * 1000, 2)
            logger.error(
                "OpenAI authentication failed",
                extra={
                    "endpoint": "openai/generate",
                    "error_type": "AuthenticationError",
                    "latency_ms": latency_ms,
                    "error_message": "OpenAI API key authentication failed",
                },
            )
            raise HTTPException(
                status_code=401,
                detail="OpenAI authentication failed",
            ) from exc
        except APIError as exc:
            self.circuit_breaker.record_failure()
            latency_ms = round((time.time() - start_time) * 1000, 2)
            logger.error(
                "OpenAI API error",
                extra={
                    "endpoint": "openai/generate",
                    "error_type": "APIError",
                    "latency_ms": latency_ms,
                    "error_message": str(exc)[:200],
                },
            )
            raise HTTPException(
                status_code=502,
                detail="OpenAI API error",
            ) from exc