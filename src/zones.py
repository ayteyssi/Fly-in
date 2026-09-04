from __future__ import annotations
from pydantic import BaseModel, Field, field_validator
from dataclasses import dataclass
from enum import StrEnum
from math import inf


class ZoneType(StrEnum):
    normal = "normal"
    blocked = "blocked"
    restricted = "restricted"
    priority = "priority"


@dataclass
class Container:
    max_capacity: int
    states: list[int]


@dataclass
class OptHub:
    """
    connections --> next hub | states | capacity
    """
    name: str
    zone: ZoneType
    connections: list[tuple[OptHub, Container]]
    states: Container
    start: bool
    end: bool
    cost: int | float = inf


class Connection(BaseModel):
    connected: tuple[str, str]
    max_link_capacity: int = Field(default=1, gt=0)


class Hub(BaseModel):
    """
    connections --> next hub | capacity
    """
    name: str = Field(min_length=1)
    coordinates: tuple[int, int]
    zone: ZoneType = ZoneType.normal
    color: None | str = None
    max_drones: int = Field(default=1, gt=0)
    start: bool = False
    end: bool = False

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if '-' in value:
            raise ValueError("'-' in name")
        return value
