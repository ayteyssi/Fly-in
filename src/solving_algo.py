from .zones import Hub, Connection, OptHub, Container


class Solver:

    def __init__(self,
                 hubs: list[Hub],
                 connections: list[Connection]) -> None:
        self.build_map(hubs, connections)

    def build_map(self,
                  hubs: list[Hub],
                  connections: list[Connection]) -> None:
        self.map: list[OptHub] = list()
        self.containers: list[Container]
        deleted: list[str] = list()

        for hub in hubs:
            if hub.zone == "blocked":
                deleted.append(hub.name)
            else:
                new_container = Container(hub.max_drones,
                                          list())
                new_hub = OptHub(hub.name,
                                 hub.zone,
                                 list(),
                                 new_container,
                                 hub.start,
                                 hub.end)
                self.map.append(new_hub)
                self.containers.append(new_container)

        for connection in connections:

            def skip_connection() -> bool:
                for hub in deleted:
                    if hub in connection.connected:
                        return True
                return False

            if skip_connection() is True:
                continue

            new_container = Container(connection.max_link_capacity,
                                      list())

            for opthub in self.map:
                if opthub.name == connection.connected[0]:
                    hub1 = opthub
                elif opthub.name == connection.connected[1]:
                    hub2 = opthub

            hub1.connections.append((hub2, new_container))
            hub2.connections.append((hub1, new_container))

    def solve_map(self) -> list[str]:
        ...
