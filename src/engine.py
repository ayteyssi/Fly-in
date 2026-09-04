from .zones import Hub, Connection
from .parsing import Parser
from .solving_algo import Solver
from .renderer import VisualizerWindow


class Engine:
    def __init__(self, path: str) -> None:
        with open(path) as file:
            self.drones, seen_line = Parser.set_drones(file)
            self.hubs: list[Hub]
            self.connections: list[Connection]
            self.hubs, self.connections = Parser.build_map(file, seen_line)

        solver = Solver(self.drones, self.hubs, self.connections)
        print("Solver init succesful")
        print(solver.solve_map())

    def start_app(self) -> None:
        ...
