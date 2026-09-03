from .zones import Hub, Connection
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
    def set_drones(file: TextIO) -> tuple[int, int]:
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
                    return drone_nb, i + 1
                except ValueError:
                    raise ParsingError("Drone number must be an integer",
                                       i, LineFormat.nb_drones)
        raise ValueError("Bad file format, no valid line to parse")

    """
    Erreurs possibles:
    - double connections
    """

    @staticmethod
    def build_map(file: TextIO, seen_line: int
                  ) -> tuple[list[Hub], list[Connection]]:
        coordinates: set[tuple[int, int]] = set()
        names: set[str] = set()
        hubs: list[Hub] = list()
        connections: list[Connection] = list()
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

            metadatas = get_metadatas(' '.join(line[4:]))
            for key in metadatas.keys():
                if key not in ["color", "zone", "max_drones"]:
                    raise ParsingError("Bad format for metadatas, unknown"
                                       f" metadata \"{key}\"",
                                       i, MetadataFormat.hub)

            if "zone" in metadatas.keys() and metadatas["zone"] == "blocked":
                blocked = True
            else:
                blocked = False
            if start is True:
                args["start"] = True
                if blocked is True:
                    raise ParsingError("The start zone cannot be blocked",
                                       i, LineFormat.start_hub)
            elif end is True:
                args["end"] = True
                if blocked is True:
                    raise ParsingError("The end zone cannot be blocked",
                                       i, LineFormat.end_hub)

            args.update(metadatas)
            try:
                hubs.append(Hub(**args))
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
            connected = line[1].split('-')
            if connected[0] not in names:
                raise ParsingError(f"Unknown hub {connected[0]}",
                                   i, LineFormat.connection)
            if connected[1] not in names:
                raise ParsingError(f"Unknown hub {connected[1]}",
                                   i, LineFormat.connection)
            if connected[0] == connected[1]:
                raise ParsingError("Cannot connect a hub with itself",
                                   i, LineFormat.connection)

            for hub in hubs:
                if hub.name == connected[0]:
                    hub1 = hub
                if hub.name == connected[1]:
                    hub2 = hub

            for connection in connections:
                if (hub1 in connection.connected
                        and hub2 in connection.connected):
                    raise ParsingError("This connection has already been"
                                       " created",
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

            new_connection = {
                "connected": (hub1.name, hub2.name),
                "max_link_capacity": capacity
            }
            connections.append(Connection(**new_connection))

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
            i += seen_line + 1
            line = line.split("#")[0]
            line = line.rstrip()
            if len(line) != 0:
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
        return hubs, connections
