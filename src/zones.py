from __future__ import annotations
from pydantic import BaseModel, Field, field_validator
from dataclasses import dataclass
from enum import StrEnum


class ZoneType(StrEnum):
    normal = "normal"
    blocked = "blocked"
    restricted = "restricted"
    priority = "priority"


@dataclass
class OptHub:#dégager les blocked
    name: str
    zone: ZoneType
    connections: list[tuple[OptHub, dict[int, int]]]#dégager les blocked
    states: dict[int, int]
    start: bool
    end: bool


class Hub(BaseModel):
    """
    connections --> next hub | capacity
    """
    name: str = Field(min_length=1)
    coordinates: tuple[int, int]
    zone: ZoneType = ZoneType.normal
    color: None | str = None
    max_drones: int = Field(default=1, gt=0)
    connections: list[tuple[Hub, int]] = list()
    start: bool = False
    end: bool = False

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if '-' in value:
            raise ValueError("'-' in name")
        return value
