"""Which Token Factory model does which generation task, with explicit reasoning and token settings (ADR-008).

Model IDs are from https://docs.sarvam.ai/api/getting-started/models.md (Model IDs table, checked 2026-12-27).
Confirm them against `GET https://api.sarvam.ai/v2/models` with `scripts/verify_sarvam.py --open-weight`
(the owner runs it; it needs no key for that listing).

Language coverage: Sarvam publishes no language list for the open-weight models ("See the model page";
the model pages list none). So an open-weight model serves a language only after `eval/run_eval.py --model`
passes for it, and the owner adds the language to `enabled_languages` here. Until then only sarvam-105b
serves every language. sarvam-105b covers the 11 languages (ADR-006 probe, 2026-12-26).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.languages import REGISTRY


@dataclass(frozen=True)
class ModelSpec:
    id: str
    family: str  # "chat" (sarvam-105b pool) or "open_weight" (default-models pool)
    reasoning_effort: str
    max_tokens: int
    temperature: float
    enabled_languages: frozenset[str]
    note: str


ALL_LANGUAGES = frozenset(s.code for s in REGISTRY.all())

GENERATION_MODELS: dict[str, ModelSpec] = {
    "sarvam-105b": ModelSpec(
        id="sarvam-105b",
        family="chat",
        # Reasoning off, as in ADR-006; 4000 stays under the Starter cap of 4096.
        reasoning_effort="none",
        max_tokens=4000,
        temperature=0.3,
        enabled_languages=ALL_LANGUAGES,
        note="Primary. Probe-verified for all 11 languages (ADR-006).",
    ),
    "glm5.3-flash": ModelSpec(
        id="glm5.3-flash",
        family="open_weight",
        # GLM-5.3 Flash always reasons and defaults to "high"; "low" is the cheapest it accepts. Reasoning
        # shares max_tokens, so the budget is larger than sarvam-105b's.
        reasoning_effort="low",
        max_tokens=8000,
        temperature=0.3,
        enabled_languages=frozenset(),  # enable per language after run_eval.py --model glm5.3-flash passes
        note="Default second model. Rs 13.5 / Rs 45 per 1M tokens.",
    ),
    "deepseekv4.1-flash-1214": ModelSpec(
        id="deepseekv4.1-flash-1214",
        family="open_weight",
        reasoning_effort="none",  # documented for this model; turns thinking off
        max_tokens=4000,
        temperature=0.3,
        enabled_languages=frozenset(),  # enable per language after run_eval.py --model passes
        note="Second option. Rs 14 / Rs 55 per 1M tokens, introductory through 2026.",
    ),
}

QUIZ_PRIMARY = "sarvam-105b"
QUIZ_SECONDARY = "glm5.3-flash"
QUIZ_PROMPT_VERSION = "quiz-v2-evidence"


def model_spec(model_id: str) -> ModelSpec:
    try:
        return GENERATION_MODELS[model_id]
    except KeyError:
        raise ValueError(f"unknown generation model: {model_id}") from None


def serves(model_id: str, language: str, registry_models: dict[str, ModelSpec] | None = None) -> bool:
    models = registry_models or GENERATION_MODELS
    spec = models.get(model_id)
    return spec is not None and language in spec.enabled_languages
