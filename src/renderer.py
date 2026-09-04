from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QSplitter,
    QTreeView,
    QGraphicsView,
    QFileSystemModel,
    QGraphicsEllipseItem
)
from PySide6.QtGui import (
    QColor,
    QBrush
)
from matplotlib.colors import to_hex
from .zones import Hub, Connection
from .engine import Engine


class FileTree(QTreeView):

    def __init__(self, path: str) -> None:
        super().__init__()

        model = QFileSystemModel(self)
        model.setRootPath(path)

        self.setModel(model)

        # Start at the filesystem root
        self.setRootIndex(
            model.index(path)
        )

        for column in range(1, 4):
            self.hideColumn(column)
        self.header().hide()
        model.setNameFilters(["*.txt"])
        model.setNameFilterDisables(False)


class Drone():
    ...


class Cell(QGraphicsEllipseItem):

    def __init__(self, hub: Hub) -> None:
        super().__init__(
            -30,
            -30,
            30 * 2,
            30 * 2
        )

        self.name = hub.name
        self.setPos(*hub.coordinates)
        if hub.color:
            try:
                self.color = QColor(to_hex(hub.color))
            except ValueError:
                self.color = QColor(to_hex("grey"))

        self.setBrush(self.color)
        self.setPen(QColor(to_hex("white")))


class Link():
    ...


class Graph(QGraphicsView):

    def __init__(self,
                 drones: int,
                 hubs: list[Hub],
                 connections: list[Connection],
                 movements: list[str]) -> None:
        super().__init__()
        self.solution = movements
        self.build_map(hubs, connections)

    def build_map(self,
                  hubs: list[Hub],
                  connections: list[Connection]) -> None:
        self.cells: dict[str, Cell] = dict()
        self.links: list[Link] = list()

        for hub in hubs:
            self.cells[hub.name] = Cell(hub)

        # for connection in connections:
        #     self.links.append(...)


class VisualizerWindow(QMainWindow):

    def __init__(self,
                 engine: Engine) -> None:
        super().__init__()

        self.setWindowTitle("Fly-in Visualizer")
        self.resize(1000, 700)
        splitter = QSplitter()
        self.setCentralWidget(splitter)

        self.file_tree = FileTree("./maps/")
        splitter.addWidget(self.file_tree)

        try:
            self.graph = Graph()#faire le tree pour que quand double click sur un file, ça trigger cette ligne
        except ...:
            ...
        splitter.addWidget()

        splitter.setSizes([250, 750])
