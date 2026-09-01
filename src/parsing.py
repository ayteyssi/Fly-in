from .zones import Hub
from typing import TextIO
from enum import StrEnum
from pydantic import ValidationError


class MetadataFormat(StrEnum):
    hub = (
        "[metadata1=<value1> metadata2=<value2> ...]\n"
        "Possible metadatas:\n"
        "- zone=<type> (default: normal, "
        "possible type: normal, blocked, restricted or priority)\n"
        "- color=<value> (default: none)\n"
        "- max_drones=<integer> (default: 1)"
    )
    connection = "[max_link_capacity=<integer>]"


class LineFormat(StrEnum):
    nb_drones = "nb_drones: <integer>"
    start_hub = "start_hub: <name> <x> <y> [metadata]"
    end_hub = "end_hub: <name> <x> <y> [metadata]"
    hub = "hub: <name> <x> <y> [metadata]"
    connection = "connection: <name1>-<name2> [metadata]"
    start = (
        "<line type>: ...\n"
        "Possible line types:\n"
        "- hub\n"
        "- start_hub\n"
        "- end_hub\n"
        "- connection"
    )


class ParsingError(Exception):
    def __init__(self,
                 msg: str,
                 line: int,
                 expected_format: LineFormat | MetadataFormat) -> None:
        self.msg = msg
        self.line = line
        self.expected_format = expected_format


class Parser:
    @staticmethod
    def set_drones(file: TextIO) -> int:
        for i, line in enumerate(file):
            line = line.rstrip()
            if not line.startswith("#") and len(line) != 0:
                line = line.split(" ")

                if len(line) < 2:
                    raise ParsingError("Missing element(s)",
                                       i, LineFormat.nb_drones)
                if line[0] != "nb_drones:":
                    raise ParsingError("Bad format",
                                       i, LineFormat.nb_drones)
                if len(line) > 2:
                    raise ParsingError("Bad format, too many elements",
                                       i, LineFormat.nb_drones)
                try:
                    drone_nb = int(line[1])
                    if drone_nb < 1:
                        raise ParsingError("Drone number must be > 0",
                                           i, LineFormat.nb_drones)
                    return drone_nb
                except ValueError:
                    raise ParsingError("Drone number must be an integer",
                                       i, LineFormat.nb_drones)
        raise ValueError("Bad file format, no valid line to parse")

    """
    Erreurs possibles:
    - double connections
    """

    @staticmethod
    def build_map(file: TextIO) -> list[Hub]:
        coordinates: set[tuple[int, int]] = set()
        names: set[str] = set()
        map: list[Hub] = list()
        start = False
        end = False

        def parse_hub(line: list[str],
                      start: bool = False,
                      end: bool = False,
                      format: LineFormat = LineFormat.hub) -> None:
            try:
                args = {
                    "name": line[1],
                    "coordinates": (int(line[2]), int(line[3]))
                }
            except ValueError:
                raise ParsingError("Coordinates must be valid integers",
                                   i, format)

            if args["name"] in names:
                raise ParsingError("Hub names must be different",
                                   i, format)
            if args["coordinates"] in coordinates:
                raise ParsingError("There can't be multiple hub at the same"
                                   " coordinates",
                                   i, format)
            names.add(args["name"])
            coordinates.add(args["coordinates"])

            if start is True:
                args["start"] = True
            elif end is True:
                args["end"] = True

            metadatas = get_metadatas(' '.join(line[4:]))
            for key in metadatas.keys():
                if key not in ["color", "zone", "max_drones"]:
                    raise ParsingError("Bad format for metadatas, unknown"
                                       f" metadata \"{key}\"",
                                       i, MetadataFormat.hub)
            args.update(metadatas)
            try:
                map.append(Hub(**args))
            except ValidationError as e:
                match e.errors()[0]["loc"][0]:
                    case "name":
                        raise ParsingError("Hub's name cannot contain a '-'"
                                           " character",
                                           i, format)
                    case "zone":
                        raise ParsingError("Bad value for zone metadata",
                                           i, MetadataFormat.hub)
                    case "max_drones":
                        raise ParsingError("max_drones should be an integer"
                                           " > 0",
                                           i, MetadataFormat.hub)

        def parse_connection(line: list[str]) -> None:
            hubs = line[1].split('-')
            if hubs[0] not in names:
                raise ParsingError(f"Unknown hub {hubs[0]}",
                                   i, LineFormat.connection)
            if hubs[1] not in names:
                raise ParsingError(f"Unknown hub {hubs[1]}",
                                   i, LineFormat.connection)
            if hubs[0] == hubs[1]:
                raise ParsingError("Cannot connect a hub with itself",
                                   i, LineFormat.connection)

            for hub in map:
                if hub.name == hubs[0]:
                    hub1 = hub
                if hub.name == hubs[1]:
                    hub2 = hub

            if hub2 in [h[0] for h in hub1.connections]:
                raise ParsingError("This connection has already been created",
                                   i, LineFormat.connection)

            capacity = 1
            if len(line) > 2:
                metadatas = line[2:]
                if len(metadatas) > 1:
                    raise ParsingError("Bad format for metadatas",
                                       i, MetadataFormat.connection)
                metadatas = metadatas[0].split("=")
                if (len(metadatas) != 2
                        or metadatas[0] != "[max_link_capacity"
                        or metadatas[1][-1] != ']'):
                    raise ParsingError("Bad format for metadatas",
                                       i, MetadataFormat.connection)
                try:
                    capacity = int(metadatas[1][:-1])
                    if capacity <= 0:
                        raise ValueError
                except ValueError:
                    raise ParsingError("max_link_capacity should be"
                                       " an integer > 0",
                                       i, MetadataFormat.connection)

            hub1.connections.append((hub2, capacity))
            hub2.connections.append((hub1, capacity))

        def get_metadatas(metadatas: str) -> dict[str, str]:
            if len(metadatas) == 0:
                return dict()
            result: dict[str, str] = dict()
            if metadatas[0] != '[' or metadatas[-1] != ']':
                raise ParsingError("Bad fomat for metadatas, incorrect square"
                                   " brackets",
                                   i, MetadataFormat.hub)
            separated_metadatas = metadatas[1:-1].split()
            for metadata in separated_metadatas:
                metadata = metadata.split("=")
                if len(metadata) != 2:
                    raise ParsingError("Bad format for metadatas",
                                       i, MetadataFormat.hub)
                if metadata[0] in result.keys():
                    raise ParsingError("Bad format for metadatas, "
                                       f"{metadata[0]} has been set 2 times",
                                       i, MetadataFormat.hub)
                result[metadata[0]] = metadata[1]
            return result

        for i, line in enumerate(file):
            line = line.rstrip()
            if not line.startswith("#") and len(line) != 0:
                line = line.split()

                if line[0] in ["hub:", "start_hub:", "end_hub:"]:
                    if len(line) < 4:
                        raise ParsingError("Bad format",
                                           i, LineFormat.hub)
                    match line[0]:
                        case "start_hub:":
                            if start is True:
                                raise ValueError(
                                    "ERROR: There must only be one start hub")
                            start = True
                            parse_hub(line, start=True,
                                      format=LineFormat.start_hub)
                        case "end_hub:":
                            if end is True:
                                raise ValueError(
                                    "ERROR: There must only be one end hub")
                            end = True
                            parse_hub(line, end=True,
                                      format=LineFormat.end_hub)
                        case _:
                            parse_hub(line)
                elif line[0] == "connection:":
                    if len(line) < 2:
                        raise ParsingError("Bad format",
                                           i, LineFormat.connection)
                    parse_connection(line)
                else:
                    print(line)
                    raise ParsingError("Bad format",
                                       i, LineFormat.start)

        if start is False:
            raise ValueError("ERROR: There must be a start hub")
        if end is False:
            raise ValueError("ERROR: There must be a end hub")
        return map
