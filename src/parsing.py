from .zones import Hub, Connection
from typing import TextIO
from enum import StrEnum
from pydantic import ValidationError


class MetadataFormat(StrEnum):
    """Define the expected syntax for supported metadata fields."""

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
    """Define the expected syntax for supported map file line types."""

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
    """Represent an error encountered while parsing a map file.

    Args:
        msg: Description of the parsing error.
        line: Line number where the error occurred.
        expected_format: Expected syntax for the invalid line or metadata,
                         if applicable.
    """

    def __init__(self,
                 msg: str,
                 line: int,
                 expected_format: LineFormat | MetadataFormat | None) -> None:
        super().__init__(msg)
        self.msg = msg
        self.line = line
        self.expected_format = expected_format


class Parser:
    """Parse drone counts, hubs, connections, and metadata from map files."""

    @staticmethod
    def set_drones(file: TextIO) -> tuple[int, int]:
        """Parse the number of drones from the first valid line in a file.

        Args:
            file: Text stream containing the map definition.

        Returns: A tuple containing the number of drones and the line number
                 where the drone count was found.

        Raises:
            ParsingError: If the drone count has an invalid format or value.
            ValueError: If no valid drone count line is found.
        """
        for i, line in enumerate(file):
            i += 1
            line = line.split('#')[0]
            line = line.rstrip()
            if len(line) != 0:
                splitted_line = line.split()

                if len(splitted_line) < 2:
                    raise ParsingError("Bad format, Missing element(s)",
                                       i, LineFormat.nb_drones)
                if splitted_line[0] != "nb_drones:":
                    raise ParsingError("Bad format",
                                       i, LineFormat.nb_drones)
                if len(splitted_line) > 2:
                    raise ParsingError("Bad format, too many elements",
                                       i, LineFormat.nb_drones)
                try:
                    drone_nb = int(splitted_line[1])
                    if drone_nb < 1:
                        raise ParsingError("Drone number must be > 0",
                                           i, None)
                    return drone_nb, i
                except ValueError:
                    raise ParsingError("Drone number must be an integer",
                                       i, LineFormat.nb_drones)
        raise ValueError("Bad file format, no valid line to parse")

    @staticmethod
    def build_map(file: TextIO, seen_line: int
                  ) -> tuple[list[Hub], list[Connection]]:
        """Parse hubs and connections from a map file.

        Args:
            file: Text stream containing the map definition.
            seen_line: Number of the last line already processed by set_drones.

        Returns: A tuple containing the parsed hubs and connections.

        Raises:
            ParsingError: If a line contains invalid syntax, metadata,
                          coordinates, hub names, or connections.
            ValueError: If the map does not contain exactly one start hub
                        and one end hub.
        """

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

            def check_name_duplicate() -> None:
                if args["name"] in names:
                    raise ParsingError("Another hub already use that name",
                                       i, format)

            def check_coordinates_duplicate() -> None:
                if args["coordinates"] in coordinates:
                    raise ParsingError("There can't be multiple hub at the "
                                       "same coordinates",
                                       i, None)

            def check_metadata() -> None:
                for key in metadatas.keys():
                    if key not in ["color", "zone", "max_drones"]:
                        raise ParsingError("Bad format for metadatas, unknown"
                                           f" metadata \"{key}\"",
                                           i, MetadataFormat.hub)

            def handle_start_blocked() -> None:
                if ("zone" in metadatas.keys()
                        and metadatas["zone"] == "blocked"):
                    if start is True:
                        metadatas["zone"] = "normal"

            def create_hubs() -> None:
                try:
                    hubs.append(Hub(**args))
                except ValidationError as e:
                    match e.errors()[0]["loc"][0]:
                        case "name":
                            raise ParsingError("Hub's name cannot contain a "
                                               "'-' character",
                                               i, format)
                        case "zone":
                            raise ParsingError("Bad value for zone metadata",
                                               i, MetadataFormat.hub)
                        case "max_drones":
                            raise ParsingError("max_drones should be an "
                                               "integer > 0",
                                               i, None)

            class Args(dict):  # So mypy is happy
                name: str
                coordinates: tuple[int, int]
            try:
                args = Args(**{
                    "name": line[1],
                    "coordinates": (int(line[2]), int(line[3]))
                })
            except ValueError:
                raise ParsingError("Coordinates must be valid integers",
                                   i, format)

            args["start"] = start
            args["end"] = end

            check_name_duplicate()
            check_coordinates_duplicate()

            names.add(args["name"])
            coordinates.add(args["coordinates"])

            metadatas = get_metadatas(' '.join(line[4:]))
            check_metadata()

            handle_start_blocked()

            args.update(metadatas)
            create_hubs()

        def parse_connection(line: list[str]) -> None:

            def check_connected_format() -> None:
                if len(connected) != 2:
                    raise ParsingError("Bad format",
                                       i, LineFormat.connection)

            def check_hub_exist() -> None:
                if connected[0] not in names:
                    raise ParsingError(f"Unknown hub {connected[0]}",
                                       i, None)
                if connected[1] not in names:
                    raise ParsingError(f"Unknown hub {connected[1]}",
                                       i, None)

            def check_connection_on_itself() -> None:
                if connected[0] == connected[1]:
                    raise ParsingError("Cannot connect a hub with itself",
                                       i, LineFormat.connection)

            def check_connection_already_exists() -> None:
                for connection in connections:
                    if (connected[0] in connection.connected
                            and connected[1] in connection.connected):
                        raise ParsingError("This connection has already been"
                                           " created",
                                           i, None)

            connected = line[1].split('-')
            check_connected_format()

            check_hub_exist()
            check_connection_on_itself()

            check_connection_already_exists()

            capacity = 1
            if len(line) > 2:
                metadatas = line[2:]
                if len(metadatas) > 1:
                    raise ParsingError("Bad format for metadatas",
                                       i, MetadataFormat.connection)
                metadatas = metadatas[0].split("=")
                if metadatas[0] != "[]":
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
                                           i, None)

            class NewConnection(dict):  # Again so mypy is happy
                connected: tuple[str, str]
                max_link_capacity: int
            new_connection = NewConnection(**{
                "connected": (connected[0], connected[1]),
                "max_link_capacity": capacity
            })
            connections.append(Connection(**new_connection))

        def get_metadatas(metadatas: str) -> dict[str, str]:

            def check_square_brackets() -> None:
                if metadatas[0] != '[' or metadatas[-1] != ']':
                    raise ParsingError("Bad fomat for metadatas, incorrect "
                                       "square brackets",
                                       i, MetadataFormat.hub)

            def check_key_value_format() -> None:
                if len(splitted_metadata) != 2:
                    raise ParsingError("Bad format for metadatas",
                                       i, MetadataFormat.hub)

            def check_metadata_double_set() -> None:
                if splitted_metadata[0] in result.keys():
                    raise ParsingError("Bad format for metadatas, "
                                       f"{splitted_metadata[0]} has been "
                                       "set 2 times",
                                       i, None)

            if len(metadatas) == 0:
                return dict()
            result: dict[str, str] = dict()

            check_square_brackets()

            separated_metadatas = metadatas[1:-1].split()
            for metadata in separated_metadatas:
                splitted_metadata = metadata.split("=")

                check_key_value_format()
                check_metadata_double_set()

                result[splitted_metadata[0]] = splitted_metadata[1]
            return result

        def check_line_lenght() -> None:
            if len(splitted_line) < 4:
                raise ParsingError("Bad format",
                                   i, LineFormat.hub)

        def check_double_start() -> None:
            if start is True:
                raise ValueError(
                    "ERROR: There must only be one start hub")

        def check_double_end() -> None:
            if end is True:
                raise ValueError(
                    "ERROR: There must only be one end hub")

        for i, line in enumerate(file):
            i += seen_line + 1
            line = line.split("#")[0]
            line = line.rstrip()
            if len(line) != 0:
                splitted_line = line.split()

                if splitted_line[0] in ["hub:", "start_hub:", "end_hub:"]:
                    check_line_lenght()

                    match splitted_line[0]:
                        case "start_hub:":
                            check_double_start()
                            start = True
                            parse_hub(splitted_line, start=True,
                                      format=LineFormat.start_hub)

                        case "end_hub:":
                            check_double_end()
                            end = True
                            parse_hub(splitted_line, end=True,
                                      format=LineFormat.end_hub)

                        case _:
                            parse_hub(splitted_line)

                elif splitted_line[0] == "connection:":
                    if len(splitted_line) < 2:
                        raise ParsingError("Bad format",
                                           i, LineFormat.connection)
                    parse_connection(splitted_line)
                else:
                    raise ParsingError("Bad format, unknown line type",
                                       i, LineFormat.start)

        if start is False:
            raise ValueError("ERROR: There must be a start hub")
        if end is False:
            raise ValueError("ERROR: There must be a end hub")
        return hubs, connections
