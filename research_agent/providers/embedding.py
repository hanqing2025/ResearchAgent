from __future__ import annotations

import hashlib
import re
from typing import Protocol

import numpy as np

from ..config import get_required_env
from .openai_compat import openai_client_kwargs


class EmbeddingClient(Protocol):
    model: str

    def embed(self, texts: list[str]) -> np.ndarray:
        raise NotImplementedError


class OpenAIEmbeddingClient:
    def __init__(self, model: str):
        from openai import OpenAI

        self.model = model
        self.client = OpenAI(**openai_client_kwargs())

    def embed(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, 0), dtype=np.float32)
        response = self.client.embeddings.create(model=self.model, input=texts)
        vectors = [item.embedding for item in response.data]
        return np.asarray(vectors, dtype=np.float32)


class VoyageEmbeddingClient:
    def __init__(self, model: str):
        import voyageai

        self.model = model
        self.client = voyageai.Client(api_key=get_required_env("VOYAGE_API_KEY"))

    def embed(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, 0), dtype=np.float32)
        response = self.client.embed(texts=texts, model=self.model, input_type="document")
        return np.asarray(response.embeddings, dtype=np.float32)


class LocalHashEmbeddingClient:
    def __init__(self, model: str, dimensions: int = 1024):
        self.model = model
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> np.ndarray:
        vectors = np.zeros((len(texts), self.dimensions), dtype=np.float32)
        for row, text in enumerate(texts):
            for token in _tokenize(text):
                digest = hashlib.sha1(token.encode("utf-8")).digest()
                idx = int.from_bytes(digest[:4], "big") % self.dimensions
                sign = 1.0 if digest[4] % 2 == 0 else -1.0
                vectors[row, idx] += sign
            norm = np.linalg.norm(vectors[row])
            if norm > 0:
                vectors[row] /= norm
        return vectors


def create_embedding_client(settings: dict) -> EmbeddingClient:
    cfg = settings.get("embedding", {})
    provider = cfg.get("provider", "openai")
    model = cfg.get("model", "text-embedding-3-large")
    if provider == "openai":
        return OpenAIEmbeddingClient(model)
    if provider == "voyage":
        return VoyageEmbeddingClient(model)
    if provider in {"local_hash", "hash"}:
        return LocalHashEmbeddingClient(model)
    raise ValueError(f"Unknown embedding provider: {provider}")


def _tokenize(text: str) -> list[str]:
    text = text.lower()
    latin_tokens = re.findall(r"[a-z0-9][a-z0-9_\-]{1,}", text)
    cjk_tokens = re.findall(r"[\u4e00-\u9fff]", text)
    return latin_tokens + cjk_tokens
