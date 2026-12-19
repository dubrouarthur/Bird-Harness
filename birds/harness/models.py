"""Optional reasoning flag. The standalone client has no model registry."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelSpec:
    work_reasoning: bool = True


def spec_of(llm) -> ModelSpec | None:
    m = getattr(llm, "model_spec", None)
    if m is None:
        cur = getattr(llm, "current", None)
        m = getattr(cur, "model_spec", None) if cur is not None else None
    return m if isinstance(m, ModelSpec) else None


def work_reasoning(llm) -> bool:
    m = spec_of(llm)
    return m.work_reasoning if m is not None else True
