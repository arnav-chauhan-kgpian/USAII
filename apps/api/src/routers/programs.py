"""Program catalog routes — the seeded benefit programs and their rules."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

import engine_service as es  # light: heavy AI imports are lazy inside it

router = APIRouter()


@router.get("")
async def list_programs() -> dict:
    programs = es.list_programs()
    return {"count": len(programs), "programs": programs}


@router.get("/{program_code}/rules")
async def program_rules(program_code: str) -> dict:
    prog = next(
        (p for p in es.list_programs() if p["code"] == program_code.upper()), None
    )
    if not prog:
        raise HTTPException(404, f"Unknown program {program_code}")
    from rules_adapter import specs_for_benefit  # lazy

    specs = specs_for_benefit(es._bundle().rules, prog["benefit_id"])
    return {
        "program": prog,
        "rules": [
            {
                "rule_code": s.rule_code,
                "rule_type": s.rule_type,
                "description": s.description,
                "citation": s.citation,
                "is_hard_requirement": s.is_hard_requirement,
            }
            for s in specs
        ],
    }
