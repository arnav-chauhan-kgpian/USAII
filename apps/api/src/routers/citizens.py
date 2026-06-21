"""Citizen profile CRUD — persisted to the database."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api_schemas import CitizenProfileIn
from db import Citizen, User, get_session
from deps import get_current_user, new_id

router = APIRouter()


def _serialize(c: Citizen) -> dict:
    return {
        "id": c.id,
        "owner_user_id": c.owner_user_id,
        "profile": c.profile,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
    }


@router.post("", status_code=201)
async def create_citizen(
    profile: CitizenProfileIn,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    citizen = Citizen(
        id=new_id("citizen"),
        owner_user_id=user.id,
        profile=profile.model_dump(exclude_none=True),
    )
    session.add(citizen)
    await session.commit()
    return _serialize(citizen)


@router.get("")
async def list_citizens(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    rows = (
        await session.scalars(
            select(Citizen).where(Citizen.owner_user_id == user.id)
        )
    ).all()
    return {"count": len(rows), "citizens": [_serialize(c) for c in rows]}


@router.get("/{citizen_id}")
async def get_citizen(
    citizen_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    c = await session.get(Citizen, citizen_id)
    if not c:
        raise HTTPException(404, "Citizen not found")
    return _serialize(c)


@router.patch("/{citizen_id}")
async def update_citizen(
    citizen_id: str,
    profile: CitizenProfileIn,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    c = await session.get(Citizen, citizen_id)
    if not c:
        raise HTTPException(404, "Citizen not found")
    merged = {**(c.profile or {}), **profile.model_dump(exclude_none=True)}
    c.profile = merged
    await session.commit()
    return _serialize(c)
