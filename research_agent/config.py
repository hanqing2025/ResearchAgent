from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .models import Conference


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class AppConfig:
    root: Path
    settings: dict[str, Any]
    conferences: dict[str, Conference]

    @property
    def sqlite_path(self) -> Path:
        path = Path(self.settings.get("cache", {}).get("sqlite_path", "cache/papers.db"))
        return path if path.is_absolute() else self.root / path

    @property
    def output_dir(self) -> Path:
        path = Path(self.settings.get("output", {}).get("dir", "output"))
        return path if path.is_absolute() else self.root / path


def load_config(root: Path | None = None) -> AppConfig:
    root = root or ROOT
    _load_dotenv(root / ".env")
    settings = _load_yaml(root / "config" / "settings.yaml")
    raw_confs = _load_yaml(root / "config" / "conferences.yaml")
    conferences = {
        key: Conference(
            key=key,
            name=value["name"],
            fetcher=value["fetcher"],
            params=value.get("params", {}),
            enrich_with=value.get("enrich_with"),
        )
        for key, value in raw_confs.items()
    }
    return AppConfig(root=root, settings=settings, conferences=conferences)


def get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ValueError(f"YAML file must contain a mapping: {path}")
    return data


def _load_dotenv(path: Path) -> None:
    try:
        from dotenv import load_dotenv
    except ModuleNotFoundError:
        if not path.exists():
            return
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
        return
    load_dotenv(path)
