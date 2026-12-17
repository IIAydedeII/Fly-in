from __future__ import annotations
import re
from enum import Enum
from typing import ClassVar, AbstractSet
from pydantic import BaseModel, Field, ConfigDict, model_validator, PrivateAttr


class ParseError(Exception):
    pass


class Drone:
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

    hub_type: HubType = Field(default_factory=HubType)
    name: str = Field(min_length=1)
    x: int
    y: int
    metadata: HubMetadata = Field(default_factory=HubMetadata)

    _drones: set[Drone] = PrivateAttr(default_factory=set[Drone])

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Hub):
            return NotImplemented

        return self.name == other.name

    def __hash__(self) -> int:
        return hash(self.name)

    PATTERN: ClassVar = RegexBuilder(
        [
            rf"(?P<hub_type>{"|".join(list(HubType))}):",
            r"(?P<name>[^-\s]+)",
            r"(?P<x>-?\d+)",
            r"(?P<y>-?\d+)",
            r"(?P<metadata>\[(?:\w+=\w+\s*)+\])?",
        ]
    ).pattern

    @property
    def drones(self) -> AbstractSet[Drone]:
        return frozenset(self._drones)

    def add_drone(self, candidate: Drone) -> None:
        if (
            self.hub_type == HubType.HUB
            and len(self._drones) + 1 > self.metadata.max_drones
        ):
            raise ValueError("Max Capacity")
        self._drones.add(candidate)

    def get_drone(self) -> Drone:
        return next(iter(self._drones))

    def remove_drone(self, drone: Drone) -> None:
        self._drones.remove(drone)

    @classmethod
    def parse(cls, line: str) -> Hub | None:
        match = cls.PATTERN.fullmatch(line.strip())

        if not match:
            return None

        data = match.groupdict()
        data["metadata"] = dict(
            re.findall(r"(\w+)=(\w+)", data["metadata"] or "")
        )

        return cls(**data)  # type: ignore [arg-type]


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

    def connects(self, hub: Hub) -> bool:
        return hub == self.hub1 or hub == self.hub2

    def get_other_hub(self, hub: Hub) -> Hub:
        if hub == self.hub1:
            return self.hub2
        if hub == self.hub2:
            return self.hub1
        raise ValueError(f"Hub {hub.name} is not part of this connection")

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


Graph = dict[Hub, dict[Hub, Connection]]
Costs = dict[Hub, int]


class Map(BaseModel):
    nb_drones: int = Field(ge=1)
    start_hub: Hub
    end_hub: Hub
    hubs: set[Hub]
    connections: set[Connection]

    _graph: Graph = PrivateAttr(default_factory=Graph)
    _costs: Costs = PrivateAttr(default_factory=Costs)

    NB_DRONES_PATTERN: ClassVar = RegexBuilder(
        [r"nb_drones:", r"(?P<nb>\d+)"]
    ).pattern

    @model_validator(mode="after")
    def _build_graph(self) -> Map:
        graph: Graph = {hub: {} for hub in self.hubs}

        for connection in self.connections:
            h1, h2 = connection.hub1, connection.hub2

            graph[h1][h2] = connection
            graph[h2][h1] = connection

        self._graph = graph
        return self

    @model_validator(mode="after")
    def _calculate_costs(self) -> Map:
        self._costs = self._dijkstra()
        return self

    def _dijkstra(self) -> Costs:
        costs: Costs = {self.start_hub: 0}
        candidates: set[Hub] = set(costs)

        while candidates:
            hub = min(candidates, key=lambda c: costs.get(c, 0))
            for n in self.get_neighbors(hub):
                if n in costs:
                    continue
                match n.metadata.zone:
                    case Zone.RESTRICTED:
                        cost = 2
                    case Zone.BLOCKED:
                        break
                    case _:
                        cost = 1
                costs.setdefault(n, costs.get(hub, 0) + cost)
                candidates.add(n)
            candidates.remove(hub)

        return costs

    @property
    def graph(self) -> Graph:
        return self._graph

    @property
    def costs(self) -> Costs:
        return self._costs

    def get_neighbors(self, hub: Hub) -> list[Hub]:
        return list(self._graph[hub])

    def get_connection(self, hub1: Hub, hub2: Hub) -> Connection | None:
        return self._graph.get(hub1, {}).get(hub2)

    def are_connected(self, hub1: Hub, hub2: Hub) -> bool:
        return hub2 in self._graph.get(hub1, {})

    def transfer_drone(self, source: Hub, destination: Hub) -> None:
        connection = self.get_connection(source, destination)

        if connection is None:
            print("Hubs are not connected")

        if not source.drones:
            print("Source hub has no drones")

        if len(destination.drones) >= destination.metadata.max_drones:
            print("Destination hub is full")

        drone = source.get_drone()

        try:
            destination.add_drone(drone)
        except ValueError:
            pass
        else:
            source.remove_drone(drone)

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

                    hub = Hub.parse(line)

                    if hub:
                        match hub.hub_type:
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

        for _ in range(nb_drones or 0):
            start_hub.add_drone(Drone())

        return cls(
            nb_drones=nb_drones or 0,
            start_hub=start_hub,
            end_hub=end_hub,
            hubs=set(hubs.values()),
            connections=connections,
        )
