from __future__ import annotations

from typing import Protocol

from ..config import get_required_env
from .openai_compat import openai_client_kwargs


class LLMClient(Protocol):
    model: str

    def complete(self, system: str, user: str, *, max_tokens: int) -> str:
        raise NotImplementedError


class OpenAIClient:
    def __init__(self, model: str):
        from openai import OpenAI

        self.model = model
        self.client = OpenAI(**openai_client_kwargs())

    def complete(self, system: str, user: str, *, max_tokens: int) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return response.choices[0].message.content or ""


class AnthropicClient:
    def __init__(self, model: str):
        import anthropic

        self.model = model
        self.client = anthropic.Anthropic(api_key=get_required_env("ANTHROPIC_API_KEY"))

    def complete(self, system: str, user: str, *, max_tokens: int) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=[
                {
                    "type": "text",
                    "text": system,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user}],
        )
        parts = []
        for block in response.content:
            text = getattr(block, "text", None)
            if text:
                parts.append(text)
        return "\n".join(parts)


def create_llm_client(settings: dict) -> LLMClient:
    cfg = settings.get("llm", {})
    provider = cfg.get("provider", "openai")
    model = cfg.get("model", "gpt-4o-mini")
    if provider == "openai":
        return OpenAIClient(model)
    if provider == "anthropic":
        return AnthropicClient(model)
    raise ValueError(f"Unknown LLM provider: {provider}")
