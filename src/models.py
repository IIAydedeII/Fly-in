from __future__ import annotations
import re
from enum import Enum
from typing import ClassVar
from pydantic import BaseModel, Field, ConfigDict, model_validator


class ParseError(Exception):
    pass


class Zone(str, Enum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class HubType(str, Enum):
    HUB = "hub"
    START_HUB = "start_hub"
    END_HUB = "end_hub"


class RegexBuilder:
    def __init__(self, patterns: list[str], separator: str = r"(?:$|\s+)"):
        self._pattern = re.compile(separator.join(patterns))

    @property
    def pattern(self) -> re.Pattern[str]:
        return self._pattern


class HubMetadata(BaseModel):
    model_config = ConfigDict(frozen=True)

    zone: Zone = Field(default=Zone.NORMAL)
    color: str | None = Field(default=None)
    max_drones: int = Field(default=1, ge=1)


class Hub(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str = Field(min_length=1)
    x: int
    y: int
    metadata: HubMetadata = Field(default_factory=HubMetadata)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Hub):
            return NotImplemented

        return self.name == other.name

    def __hash__(self) -> int:
        return hash(self.name)

    PATTERN: ClassVar = RegexBuilder(
        [
            rf"(?P<type>{"|".join(list(HubType))}):",
            r"(?P<name>[^-\s]+)",
            r"(?P<x>-?\d+)",
            r"(?P<y>-?\d+)",
            r"(?P<metadata>\[(?:\w+=\w+\s*)+\])?",
        ]
    ).pattern

    @classmethod
    def parse(cls, line: str) -> tuple[HubType, Hub] | None:
        match = cls.PATTERN.fullmatch(line.strip())

        if not match:
            return None

        data = match.groupdict()
        hub_type = HubType(data.pop("type"))
        data["metadata"] = dict(
            re.findall(r"(\w+)=(\w+)", data["metadata"] or "")
        )

        return hub_type, cls(**data)  # type: ignore [arg-type]


class ConnectionMetadata(BaseModel):
    model_config = ConfigDict(frozen=True)

    max_link_capacity: int = Field(default=1, ge=1)


class Connection(BaseModel):
    model_config = ConfigDict(frozen=True)

    hub1: Hub
    hub2: Hub
    metadata: ConnectionMetadata = Field(default_factory=ConnectionMetadata)

    PATTERN: ClassVar = RegexBuilder(
        [
            r"connection: (?P<name1>[^-\s]+)-(?P<name2>[^-\s]+)",
            r"(?P<metadata>\[(?:\w+=\w+\s*)+\])?",
        ]
    ).pattern

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Connection):
            return NotImplemented

        return frozenset((self.hub1, self.hub2)) == frozenset(
            (other.hub1, other.hub2)
        )

    def __hash__(self) -> int:
        return hash(frozenset((self.hub1, self.hub2)))

    @model_validator(mode="after")
    def validate_connection(self) -> Connection:
        if self.hub1 == self.hub2:
            raise ValueError("A hub cannot connect to itself")
        return self

    @classmethod
    def parse(cls, line: str, hubs: dict[str, Hub]) -> Connection | None:
        match = cls.PATTERN.fullmatch(line.strip())

        if not match:
            return None

        data = match.groupdict()

        name1, name2 = data["name1"], data["name2"]

        for name in (name1, name2):
            if name not in hubs:
                raise ParseError("No such hub defined:", name)

        data["hub1"] = hubs[name1]
        data["hub2"] = hubs[name2]

        data["metadata"] = dict(
            re.findall(r"(\w+)=(\w+)", data["metadata"] or "")
        )

        return cls(**data)  # type: ignore [arg-type]


class Map(BaseModel):
    nb_drones: int = Field(ge=1)
    start_hub: Hub
    end_hub: Hub
    hubs: set[Hub]
    connections: set[Connection]

    NB_DRONES_PATTERN: ClassVar = RegexBuilder(
        [r"nb_drones:", r"(?P<nb>\d+)"]
    ).pattern

    @classmethod
    def _parse_nb_drones(cls, line: str) -> int | None:
        match = cls.NB_DRONES_PATTERN.fullmatch(line)

        if not match:
            return None

        return int(match.group("nb"))

    @classmethod
    def from_file(cls, file_path: str) -> Map:
        nb_drones = None
        start_hub = None
        end_hub = None
        hubs: dict[str, Hub] = {}
        connections: set[Connection] = set()

        try:
            with open(file_path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()

                    if not line or line.startswith("#"):
                        continue

                    if nb_drones is None:
                        nb_drones = cls._parse_nb_drones(line)

                        if nb_drones is None:
                            raise ParseError("nb_drones")

                        continue

                    parsed_hub = Hub.parse(line)

                    if parsed_hub:
                        hub_type, hub = parsed_hub

                        match hub_type:
                            case HubType.START_HUB:
                                start_hub = hub
                            case HubType.END_HUB:
                                end_hub = hub
                            case _:
                                pass

                        if hub.name in hubs:
                            raise ParseError("Duplicate hub")

                        hubs.update({hub.name: hub})

                        continue

                    connection = Connection.parse(line, hubs)

                    if connection:
                        if connection in connections:
                            raise ParseError("Duplicate connection")

                        connections.add(connection)

                        continue

                    raise ParseError("Useless line")

                if start_hub is None:
                    raise ParseError("Missing start_hub")

                if end_hub is None:
                    raise ParseError("Missing end_hub")

        except OSError as e:
            raise ParseError("File error") from e

        return cls(
            nb_drones=nb_drones or 0,
            start_hub=start_hub,
            end_hub=end_hub,
            hubs=set(hubs.values()),
            connections=connections,
        )
