from math import inf
from .zones import Hub, Connection, OptHub, Container


class Solver:
    """Find and apply paths for drones through a constrained map."""

    def __init__(self,
                 drones: int,
                 hubs: list[Hub],
                 connections: list[Connection]) -> None:
        """Initialize a solver with the drones and map to solve.

        Args: drones: Number of drones that must travel through the map.
        hubs: Hubs composing the map.
        connections: Connections between the hubs.
        """

        self.drones = drones
        self.build_map(hubs, connections)

    def build_map(self,
                  hubs: list[Hub],
                  connections: list[Connection]) -> None:
        """Build the optimized map used by the solving algorithm.

        Blocked hubs and connections involving them are excluded from the
        optimized map. Hub and connection capacities are represented by
        containers that track their availability at each turn. Restricted
        hubs are also recorded for special movement handling.

        Args:
            hubs: Hubs composing the input map.
            connections: Connections between the input hubs.
        """

        self.map: list[OptHub] = list()
        self.containers: list[Container] = list()
        self.restricted: set[str] = set()
        deleted: set[str] = set()

        for hub in hubs:
            if hub.zone == "blocked":
                deleted.add(hub.name)
            else:
                if hub.zone == "restricted":
                    self.restricted.add(hub.name)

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
                if hub.start is True:
                    new_hub.cost = 0
                    self.start = new_hub

        for connection in connections:

            if (connection.connected[0] in deleted
                    or connection.connected[1] in deleted):
                continue

            new_container = Container(connection.max_link_capacity,
                                      list())
            self.containers.append(new_container)

            for opthub in self.map:
                if opthub.name == connection.connected[0]:
                    hub1 = opthub
                elif opthub.name == connection.connected[1]:
                    hub2 = opthub

            hub1.connections.append((hub2, new_container))
            hub2.connections.append((hub1, new_container))

    def solve_map(self) -> list[str]:
        """Calculate movement sequences for all drones.

        Drones are routed one at a time using the currently available hub
        and connection capacities. The algorithm accounts for blocked,
        restricted, and priority hubs, as well as capacity constraints
        across turns.

        Returns: A list of strings containing the movements to perform on
                 each turn. Each movement identifies a drone and its
                 destination hub.

        Raises: ValueError: If no available path from the start hub to the
                end hub exists for a drone.
        """

        if self.drones == 0:
            return list()

        movements: list[str] = list()
        turn_count = 0

        def add_turn() -> None:
            nonlocal turn_count
            for container in self.containers:
                container.states.append(container.max_capacity)
            movements.append("")
            turn_count += 1

        def reset_costs() -> None:
            for hub in self.map:
                if hub.start is False:
                    hub.cost = inf

        def calculate_cost(current_hub: OptHub,
                           connection: Container,
                           next_hub: OptHub) -> int | float:
            """Find the lowest-cost path from the start to the end hub."""

            current_turn = current_hub.cost
            if isinstance(current_turn, float):
                current_turn = int(current_turn) + 1
            current_turn += 1

            while True:
                while current_turn >= turn_count:
                    add_turn()

                if connection.states[current_turn] > 0:
                    if next_hub.name in self.restricted:
                        if current_turn + 1 >= turn_count:
                            add_turn()
                        if (next_hub.states.states[current_turn] > 0
                                or next_hub.end is True):
                            current_turn += 1
                            break
                    else:
                        if (next_hub.states.states[current_turn] > 0
                                or next_hub.end is True):
                            break

                current_turn += 1

            if next_hub.zone == "priority":
                current_turn -= 0.01
            return current_turn

        def find_best_path() -> list[str]:
            """returns a list of hubs name which is the path to follow"""

            visited: set[str] = set()
            to_visit: list[OptHub] = [self.start]
            while to_visit:
                cheapest = 0
                for i, hub in enumerate(to_visit[1:], start=1):
                    if hub.cost < to_visit[cheapest].cost:
                        cheapest = i

                current = to_visit.pop(cheapest)
                for hub, connection in current.connections:

                    if hub.name not in visited:
                        if hub.cost == inf:
                            to_visit.append(hub)
                        actual_cost = calculate_cost(current, connection, hub)
                        if actual_cost < hub.cost:
                            hub.cost = actual_cost

                visited.add(current.name)
                if current.end is True:
                    break

            if current.end is False:
                raise ValueError("[ERROR] No available path to end")

            path: list[str] = [current.name]
            while current.cost != 0:
                available_hubs = [connection[0]
                                  for connection in current.connections]

                next_hub = available_hubs[0]
                for hub in available_hubs[1:]:
                    if hub.cost < next_hub.cost:
                        next_hub = hub

                current = next_hub
                path.append(current.name)

            path.reverse()
            return path

        def apply_path(path: list[str]) -> list[str]:
            """Apply a path and update hub and connection capacities.

            The path is applied to the current map state, accounting
            for travel time, hub capacities, connection capacities, and
            the special movement rules of restricted hubs.

            Args:
                path: Ordered list of hub names representing the path from
                      the start hub to the end hub.

            Returns: A list representing the path over successive turns.
                     Empty strings indicate turns during which the drone
                     is traveling between hubs without reaching a new hub.
            """

            output: list[str] = [self.start.name]

            current = self.start
            if isinstance(current.cost, float):
                current.cost = int(current.cost) + 1

            for jump in path[1:]:

                for hub, connection in current.connections:
                    if hub.name == jump:
                        if isinstance(hub.cost, float):
                            hub.cost = int(hub.cost) + 1
                        for i in range(1, hub.cost - current.cost):
                            output.append("")
                            current.states.states[current.cost + i] -= 1

                        if hub.name in self.restricted:
                            if hub.end is False:
                                hub.states.states[hub.cost] -= 1
                                current.states.states[hub.cost - 1] += 1
                            connection.states[hub.cost - 1] -= 1
                            output.append(hub.name)
                        else:
                            if hub.end is False:
                                hub.states.states[hub.cost] -= 1
                            connection.states[hub.cost] -= 1
                            output.append(hub.name)
                        current = hub

            return output

        for drone in range(1, self.drones + 1):
            path = apply_path(find_best_path())

            last_hub = self.start.name
            for i, next_hub in enumerate(path[1:]):
                if next_hub:

                    if next_hub in self.restricted:
                        movements[i - 1] += f"D{drone}-{last_hub}-{next_hub} "
                        movements[i] += f"D{drone}-{next_hub} "
                    else:
                        movements[i] += f"D{drone}-{next_hub} "
                    last_hub = next_hub

            reset_costs()

        for i in range(len(movements)):
            movements[i] = movements[i].rstrip()
        return movements[:-1]
