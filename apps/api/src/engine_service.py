"""
Engine service — a thin, cached, LAZY wrapper around the real eligibility engine.

All heavy imports (langchain / langgraph / networkx / openai via packages/ai) are
deferred until the first eligibility/programs request. This keeps the API's boot
footprint small enough for a 512MB free-tier instance: auth, health, and login
never load the AI stack. The engine still runs fully — it just initializes on
first use, not at import time.
"""
from __future__ import annotations

import functools
from typing import Any

from settings import settings


@functools.lru_cache(maxsize=1)
def _bundle() -> Any:
    # Lazy: importing this triggers knowledge/__init__ (networkx, etc.)
    import bootstrap  # noqa: F401
    from knowledge.data.seed.seed_programs import load_seed_programs

    return load_seed_programs()


def _build_reasoner() -> Any | None:
    """
    Construct the explanation LLM (Groq's OpenAI-compatible API by default).
    Returns None when no key is configured, so the engine uses its deterministic
    fallback narrative instead of making failing network calls.
    """
    if not settings.llm_active:
        return None

    import bootstrap  # noqa: F401
    from eligibility.reasoning.reasoner import LLMReasoner
    from openai import AsyncOpenAI

    if settings.llm_provider == "groq":
        client = AsyncOpenAI(api_key=settings.groq_api_key, base_url=settings.groq_base_url)
        model = settings.groq_model
    else:
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        model = settings.openai_chat_model

    return LLMReasoner(client=client, model=model)


@functools.lru_cache(maxsize=1)
def _engine() -> Any:
    import bootstrap  # noqa: F401
    from eligibility.engine.eligibility_engine import EligibilityEngine, EngineConfig

    reasoner = _build_reasoner()
    return EligibilityEngine(
        config=EngineConfig(
            use_llm_reasoning=reasoner is not None,
            write_audit_record=False,  # API persists its own audit rows
            ai_model=settings.active_chat_model,
        ),
        reasoner=reasoner,
    )


def list_programs() -> list[dict[str, Any]]:
    """Public catalog of the seeded benefit programs."""
    bundle = _bundle()
    out = []
    for b in bundle.benefits:
        d = b.model_dump() if hasattr(b, "model_dump") else dict(b)
        out.append(
            {
                "benefit_id": d.get("id"),
                "code": d.get("code") or d.get("program_code"),
                "name": d.get("name"),
                "agency": d.get("agency"),
                "category": str(d.get("category")) if d.get("category") else None,
                "description": d.get("description"),
                "rule_count": sum(1 for r in bundle.rules if r.benefit_id == d.get("id")),
            }
        )
    return out


def _coerce_profile(profile: Any) -> Any:
    from schemas.citizen import CitizenProfile

    if isinstance(profile, CitizenProfile):
        return profile
    if isinstance(profile, dict):
        return CitizenProfile(**profile)
    raise TypeError("profile must be a CitizenProfile or dict")


async def evaluate_program(
    *,
    profile: Any,
    benefit_id: str,
    program_code: str,
    program_name: str | None = None,
    citizen_id: str | None = None,
) -> Any:
    """Run the real engine for a single program. Returns EligibilityResponse."""
    from eligibility.rules.evaluator import EvaluationContext
    from rules_adapter import build_dynamic_thresholds, specs_for_benefit

    cp = _coerce_profile(profile)
    rules = specs_for_benefit(_bundle().rules, benefit_id, cp.household_size)
    ctx = EvaluationContext(
        citizen_profile=cp,
        dynamic_thresholds=build_dynamic_thresholds(cp.household_size),
    )
    return await _engine().evaluate(
        citizen_profile=cp,
        program_code=program_code,
        benefit_id=benefit_id,
        program_name=program_name,
        rules=rules,
        citizen_id=citizen_id,
        evaluation_context=ctx,
    )


async def evaluate_all(*, profile: Any, citizen_id: str | None = None) -> list[Any]:
    """Evaluate every seeded program for the profile."""
    results = []
    for prog in list_programs():
        resp = await evaluate_program(
            profile=profile,
            benefit_id=prog["benefit_id"],
            program_code=prog["code"],
            program_name=prog["name"],
            citizen_id=citizen_id,
        )
        results.append((prog, resp))
    return results
