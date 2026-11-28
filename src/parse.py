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
            for i, line in enumerate(f):
                if line.startswith("#"):
                    continue
                print(line)

                if i == 0:
                    match = re.match(r"nb_drones: (?P<nb>\d+)", line)
                    if match is None:
                        raise ParseError("nb_drones")
                    nb_drones = match.group("nb")

                match = re.match(
                    # r"hub: (?P<name>[^-\s]+) (?P<x>-?\d+) (?P<y>-?\d+)  (?P<meta>\[.\])",
                    r"hub: (?P<name>[^-\s]+) (?P<x>-?\d+) (?P<y>-?\d+)",
                    line,
                )
                if match:
                    hubs.append(
                        Hub(
                            name=match.group("name"),
                            x=match.group("x"),
                            y=match.group("y"),
                        )
                    )

                match = re.match(
                    # r"hub: (?P<name>[^-\s]+) (?P<x>-?\d+) (?P<y>-?\d+)  (?P<meta>\[.\])",
                    r"start_hub: (?P<name>[^-\s]+) (?P<x>-?\d+) (?P<y>-?\d+)",
                    line,
                )
                if match:
                    start_hub = Hub(
                        name=match.group("name"),
                        x=match.group("x"),
                        y=match.group("y"),
                    )

                match = re.match(
                    # r"hub: (?P<name>[^-\s]+) (?P<x>-?\d+) (?P<y>-?\d+)  (?P<meta>\[.\])",
                    r"end_hub: (?P<name>[^-\s]+) (?P<x>-?\d+) (?P<y>-?\d+)",
                    line,
                )
                if match:
                    end_hub = Hub(
                        name=match.group("name"),
                        x=match.group("x"),
                        y=match.group("y"),
                    )

                match = re.match(
                    r"connection: (?P<hub1>[^-\s]+)-(?P<hub2>[^-\s]+)",
                    line,
                )

                if match:
                    hubs_defined = {h.name: h for h in hubs}
                    if start_hub:
                        hubs_defined.update({start_hub.name: start_hub})
                    if end_hub:
                        hubs_defined.update({end_hub.name: end_hub})

                    # for hub_name in ("hub1", "hub2"):
                    #     hub = hubs_defined.get(match.group(hub_name))
                    #     if not hub:
                    #         raise ParseError("No such hub defined")

                    hub1 = hubs_defined.get(match.group("hub1"))
                    hub2 = hubs_defined.get(match.group("hub2"))

                    if not hub1:
                        raise ParseError(
                            "No such hub defined:", match.group("hub1")
                        )
                    if not hub2:
                        raise ParseError(
                            "No such hub defined:", match.group("hub2")
                        )

                    connections.append(Connection(name1=hub1, name2=hub2))

            print()
            print("nb_drones:", nb_drones)
            print()
            print("start_hub:", start_hub)
            print()
            print("end_hub:", end_hub)
            print()
            print("hubs:", hubs)
            print()
            print("connections:", connections)
    except OSError as e:
        print("Error:", e)
