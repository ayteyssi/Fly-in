from __future__ import annotations
from pydantic import BaseModel, Field, field_validator
from dataclasses import dataclass
from enum import StrEnum
from math import inf


class ZoneType(StrEnum):
    """Define the possible types of zones in the map."""

    normal = "normal"
    blocked = "blocked"
    restricted = "restricted"
    priority = "priority"


@dataclass
class Container:
    """Track the capacity and available capacity of a map element.

    Attributes:
        max_capacity: Maximum number of drones that can occupy or use
                      the associated map element at a given turn.
        states: Available capacity for each turn.
    """

    max_capacity: int
    states: list[int]


@dataclass
class OptHub:
    """Represent a hub optimized for use by the solving algorithm.

    Attributes:
        name: Name identifying the hub.
        zone: Type of zone associated with the hub.
        connections: Hubs directly connected to this hub and their
                     corresponding connection containers.
        states: Container tracking the hub's available capacity over time.
        start: Whether this hub is the starting hub.
        end: Whether this hub is the destination hub.
        cost: Cost of reaching the hub during path calculation.
    """
    name: str
    zone: ZoneType
    connections: list[tuple[OptHub, Container]]
    states: Container
    start: bool
    end: bool
    cost: int | float = inf


class Connection(BaseModel):
    """Represent a connection between two hubs.

    Attributes:
        connected: Names of the two hubs linked by the connection.
        max_link_capacity: Maximum number of drones that can use
                           the connection during a single turn.
    """
    connected: tuple[str, str]
    max_link_capacity: int = Field(default=1, gt=0)


class Hub(BaseModel):
    """Represent a hub defined in the input map.

    Attributes:
        name: Unique name identifying the hub.
        coordinates: Two-dimensional coordinates of the hub.
        zone: Type of zone associated with the hub.
        color: Optional color associated with the hub.
        max_drones: Maximum number of drones that can occupy the hub
                    during a single turn.
        start: Whether the hub is the starting point for drones.
        end: Whether the hub is the destination for drones.

    Raises: ValueError: If the hub name contains a '-' character. """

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
        """Validate that a hub name does not contain a '-' character."""
        if '-' in value:
            raise ValueError("'-' in name")
        return value
