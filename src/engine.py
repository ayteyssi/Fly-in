from .zones import Hub
from .parsing import Parser
from .renderer import VisualizerWindow


class Engine:
    def __init__(self, path: str) -> None:
        with open(path) as file:
            self.drones: int = Parser.set_drones(file)
            self.map: list[Hub] = Parser.build_map(file)
        #add le visualizer
