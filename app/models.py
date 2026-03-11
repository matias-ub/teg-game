from __future__ import annotations

from pydantic import BaseModel, Field


class SelectTerritoryRequest(BaseModel):
    territory_id: str = Field(..., min_length=1)


class AttackRequest(BaseModel):
    attacker_dice: int | None = Field(default=None, ge=1, le=3)
    defender_dice: int | None = Field(default=None, ge=1, le=2)


class EndPhaseRequest(BaseModel):
    pass


class FortifyRequest(BaseModel):
    troops: int = Field(..., ge=1)
