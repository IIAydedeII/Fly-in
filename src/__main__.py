import sys
from .models import Map


def main() -> None:
    file_path = sys.argv[1]
    map_ = Map.from_file(file_path)
    graph = map_.graph

    print()
    for hub, connections in graph.items():
        neighbors = ", ".join(neighbor.name for neighbor in connections)
        print(f"{hub.name:16}: {len(hub.drones) or "-"} -> {neighbors}")

    visited = set()

    hub = map_.start_hub
    visited.add(hub)
    connections = graph[hub]

    for neighbor in connections:
        if neighbor in visited:
            continue

        for _ in range(len(hub.drones)):
            map_.transfer_drone(hub, neighbor)

    print()
    for hub, connections in graph.items():
        neighbors = ", ".join(neighbor.name for neighbor in connections)
        print(f"{hub.name:16}: {len(hub.drones) or "-"} -> {neighbors}")

    print()
    print("end_hub:", map_.end_hub, sep="\n")
    print()
    print("hubs:", "\n\n".join([str(h) for h in map_.hubs]), sep="\n")
    print()
    print(
        "connections:",
        "\n\n".join([str(c) for c in map_.connections]),
        sep="\n",
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
