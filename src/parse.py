import re
from .models import Hub, Connection


class ParseError(Exception):
    pass


def parse_map(file_path: str):
    nb_drones = 0
    start_hub: Hub | None = None
    end_hub: Hub | None = None
    hubs: list[Hub] = []
    connections: list[Connection] = []
    try:
        with open(file_path, encoding="utf-8") as f:
            for line in f:
                if line.startswith("#") or line.isspace():
                    continue

                if nb_drones == 0:
                    match = re.match(r"nb_drones: (?P<nb>\d+)", line)
                    if match is None:
                        raise ParseError("nb_drones")
                    nb_drones = int(match.group("nb"))

                pattern = (
                    r"hub: (?P<name>[^-\s]+) "
                    r"(?P<x>-?\d+) "
                    r"(?P<y>-?\d+)"
                    r"(?P<metadata>\s+\[(?:\w+=\w+\s*)+\])?"
                )
                match = re.match(pattern, line)
                if match:
                    data = match.groupdict()
                    data["metadata"] = dict(
                        re.findall(r"(\w+)=(\w+)", data["metadata"] or "")
                    )
                    hubs.append(Hub(**data))

                pattern = (
                    r"start_hub: (?P<name>[^-\s]+) "
                    r"(?P<x>-?\d+) "
                    r"(?P<y>-?\d+)"
                    r"(?P<metadata>\s+\[(?:\w+=\w+\s*)+\])?"
                )
                match = re.match(pattern, line)
                if match:
                    data = match.groupdict()
                    data["metadata"] = dict(
                        re.findall(r"(\w+)=(\w+)", data["metadata"] or "")
                    )
                    start_hub = Hub(**data)

                pattern = (
                    r"end_hub: (?P<name>[^-\s]+) "
                    r"(?P<x>-?\d+) "
                    r"(?P<y>-?\d+)"
                    r"(?P<metadata>\s+\[(?:\w+=\w+\s*)+\])?"
                )
                match = re.match(pattern, line)
                if match:
                    data = match.groupdict()
                    data["metadata"] = dict(
                        re.findall(r"(\w+)=(\w+)", data["metadata"] or "")
                    )
                    end_hub = Hub(**data)

                pattern = (
                    r"connection: (?P<name1>[^-\s]+)-(?P<name2>[^-\s]+)"
                    r"(?P<metadata>\s+\[(?:\w+=\w+\s*)+\])?"
                )
                match = re.match(pattern, line)

                if match:
                    data = match.groupdict()

                    hubs_defined = {h.name: h for h in hubs}
                    if start_hub:
                        hubs_defined.update({start_hub.name: start_hub})
                    if end_hub:
                        hubs_defined.update({end_hub.name: end_hub})

                    # for hub_name in ("hub1", "hub2"):
                    #     hub = hubs_defined.get(match.group(hub_name))
                    #     if not hub:
                    #         raise ParseError("No such hub defined")

                    hub1 = hubs_defined.get(data["name1"])
                    hub2 = hubs_defined.get(data["name2"])

                    if not hub1:
                        raise ParseError("No such hub defined:", data["name1"])
                    if not hub2:
                        raise ParseError("No such hub defined:", data["name2"])

                    data["name1"] = hub1
                    data["name2"] = hub2

                    data["metadata"] = dict(
                        re.findall(r"(\w+)=(\w+)", data["metadata"] or "")
                    )

                    connections.append(Connection(**data))

            print()
            print("nb_drones:", nb_drones)
            print()
            print("start_hub:", start_hub, sep="\n")
            print()
            print("end_hub:", end_hub, sep="\n")
            print()
            print("hubs:", "\n\n".join([str(h) for h in hubs]), sep="\n")
            print()
            print(
                "connections:",
                "\n\n".join([str(c) for c in connections]),
                sep="\n",
            )
    except OSError as e:
        print("Error:", e)
