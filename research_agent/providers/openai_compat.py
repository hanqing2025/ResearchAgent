from __future__ import annotations

import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from ..config import get_required_env


def openai_client_kwargs() -> dict[str, str]:
    kwargs = {"api_key": get_required_env("OPENAI_API_KEY")}
    base_url = openai_base_url()
    if base_url:
        kwargs["base_url"] = base_url
    return kwargs


def openai_base_url() -> str:
    return os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")


def list_openai_models() -> list[str]:
    request = Request(
        f"{openai_base_url()}/models",
        headers={"Authorization": f"Bearer {get_required_env('OPENAI_API_KEY')}"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Model listing failed with HTTP {exc.code}: {body}") from exc

    return sorted(
        model["id"]
        for model in payload.get("data", [])
        if isinstance(model, dict) and model.get("id")
    )
