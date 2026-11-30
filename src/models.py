import re
from enum import Enum
from typing import ClassVar
from pydantic import BaseModel, Field


class ParseError(Exception):
    pass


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

    PATTERN: ClassVar[re.Pattern[str]] = re.compile(
        r"(?P<type>hub|start_hub|end_hub): "
        r"(?P<name>[^-\s]+) "
        r"(?P<x>-?\d+) "
        r"(?P<y>-?\d+)"
        r"(?P<metadata>\s+\[(?:\w+=\w+\s*)+\])?"
    )

    @classmethod
    def parse(cls, line: str) -> tuple[str, "Hub"] | None:
        match = cls.PATTERN.fullmatch(line.strip())

        if not match:
            return None

        data = match.groupdict()
        hub_type = data.pop("type")
        data["metadata"] = dict(
            re.findall(r"(\w+)=(\w+)", data["metadata"] or "")
        )

        return hub_type, cls(**data)


class ConnectionMetadata(BaseModel):
    max_link_capacity: int = Field(default=1, ge=1)


class Connection(BaseModel):
    name1: Hub
    name2: Hub
    metadata: ConnectionMetadata = Field(default_factory=ConnectionMetadata)

    PATTERN: ClassVar[re.Pattern[str]] = re.compile(
        r"connection: (?P<name1>[^-\s]+)-(?P<name2>[^-\s]+)"
        r"(?P<metadata>\s+\[(?:\w+=\w+\s*)+\])?"
    )

    @classmethod
    def parse(cls, line: str, hubs: dict[str, Hub]) -> "Connection | None":
        match = cls.PATTERN.fullmatch(line.strip())

        if not match:
            return None

        data = match.groupdict()

        name1, name2 = data["name1"], data["name2"]

        for name in (name1, name2):
            if name not in hubs:
                raise ParseError("No such hub defined:", name)

        data["name1"] = hubs[name1]
        data["name2"] = hubs[name2]

        data["metadata"] = dict(
            re.findall(r"(\w+)=(\w+)", data["metadata"] or "")
        )

        return cls(**data)


class Map(BaseModel):
    nb_drones: int = Field(ge=1)
    start_hub: Hub
    end_hub: Hub
    hubs: list[Hub]
    connections: list[Connection]

    NB_DRONES_PATTERN: ClassVar[re.Pattern[str]] = re.compile(
        r"nb_drones: (?P<nb>\d+)"
    )

    @classmethod
    def _parse_nb_drones(cls, line: str) -> int | None:
        match = cls.NB_DRONES_PATTERN.fullmatch(line)

        if not match:
            return None

        return int(match.group("nb"))

    @classmethod
    def from_file(cls, file_path: str) -> "Map":
        nb_drones = None
        start_hub = None
        end_hub = None
        hubs: list[Hub] = []
        connections: list[Connection] = []

        try:
            with open(file_path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()

                    if not line or line.startswith("#"):
                        continue

                    if nb_drones is None:
                        nb_drones = cls._parse_nb_drones(line)

                        if not nb_drones:
                            raise ParseError("nb_drones")

                        continue

                    parsed_hub = Hub.parse(line)

                    if parsed_hub:
                        hub_type, hub = parsed_hub

                        if hub_type == "hub":
                            hubs.append(hub)
                        elif hub_type == "start_hub":
                            start_hub = hub
                        elif hub_type == "end_hub":
                            end_hub = hub

                        continue

                    hubs_defined = {hub.name: hub for hub in hubs}

                    if start_hub:
                        hubs_defined[start_hub.name] = start_hub

                    if end_hub:
                        hubs_defined[end_hub.name] = end_hub

                    connection = Connection.parse(line, hubs_defined)

                    if connection:
                        connections.append(connection)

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
            hubs=hubs,
            connections=connections,
        )
