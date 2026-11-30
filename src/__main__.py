import sys
from .models import Map


def main() -> None:
    file_path = sys.argv[1]
    # parse.parse_map(file_path)
    map_ = Map.from_file(file_path)
    print()
    print("nb_drones:", map_.nb_drones)
    print()
    print("start_hub:", map_.start_hub, sep="\n")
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
