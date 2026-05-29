from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from ..models import Conference, Paper


class BaseFetcher(ABC):
    timeout = 30.0

    @abstractmethod
    def fetch(self, conf: Conference) -> Iterable[Paper]:
        raise NotImplementedError

    @retry(wait=wait_exponential(multiplier=1, min=1, max=8), stop=stop_after_attempt(3))
    def get_json(self, url: str, *, params: dict | None = None, headers: dict | None = None) -> dict:
        with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
            response = client.get(url, params=params, headers=headers)
            response.raise_for_status()
            return response.json()

    @retry(wait=wait_exponential(multiplier=1, min=1, max=8), stop=stop_after_attempt(3))
    def get_text(self, url: str, *, params: dict | None = None, headers: dict | None = None) -> str:
        with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
            response = client.get(url, params=params, headers=headers)
            response.raise_for_status()
            return response.text

    @retry(wait=wait_exponential(multiplier=1, min=1, max=8), stop=stop_after_attempt(3))
    def get_bytes(self, url: str, *, params: dict | None = None, headers: dict | None = None) -> bytes:
        with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
            response = client.get(url, params=params, headers=headers)
            response.raise_for_status()
            return response.content


def content_value(content: dict, key: str, default=None):
    value = content.get(key, default)
    if isinstance(value, dict) and "value" in value:
        return value["value"]
    return value
