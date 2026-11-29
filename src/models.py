from enum import Enum
from pydantic import BaseModel, Field


class Zone(str, Enum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class HubMetadata(BaseModel):
    zone: Zone = Field(default=Zone.NORMAL)
    color: str | None = Field(default=None)
    max_drones: int = Field(default=1, ge=1)


class Hub(BaseModel):
    name: str = Field(min_length=1)
    x: int
    y: int
    metadata: HubMetadata = Field(default_factory=HubMetadata)


class ConnectionMetadata(BaseModel):
    max_link_capacity: int = Field(default=1, ge=1)


class Connection(BaseModel):
    name1: Hub
    name2: Hub
    metadata: ConnectionMetadata = Field(default_factory=ConnectionMetadata)


class Map(BaseModel):
    nb_drones: int = Field(ge=1)
    start_hub: Hub
    end_hub: Hub
    hubs: list[Hub]
    connections: list[Connection]
