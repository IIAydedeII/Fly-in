import sys
from . import parse


def main():
    file_path = sys.argv[1]
    parse.parse_map(file_path)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
