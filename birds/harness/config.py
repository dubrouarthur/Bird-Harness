"""Configuration of the standalone project client."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class Config:
    workspace: Path
    runner_ask: bool | None = None
    max_calls_per_step: int = 3
    max_result_chars: int = 6000
    max_tokens: int = 1024
    context_tokens: int = 0
    timeout_s: float = 180.0
    work: Any = None
    runner_wall_s: float = 0.0
    max_side_effects: int = 5
    http_timeout: float = 15.0
    python_wall_s: float = 10.0
    audit_file: str | None = "bird_audit.jsonl"


@dataclass
class Context:
    config: Config
    http: Any
    search: Any = None
    lang: str = "fr"
    request: str = ""
    used: list[str] = field(default_factory=list)
    fetched: list[list[str]] = field(default_factory=list)

    @property
    def workspace(self) -> Path:
        return Path(self.config.workspace)
