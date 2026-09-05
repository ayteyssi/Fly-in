from PySide6.QtWidgets import (
    QMainWindow,
    QSplitter,
    QTreeView,
    QGraphicsView,
    QFileSystemModel,
    QGraphicsEllipseItem,
    QLabel
)
from PySide6.QtCore import (
    Qt,
    Signal,
    QModelIndex
)
from PySide6.QtGui import (
    QColor,
    QBrush
)
from matplotlib.colors import to_hex
from .zones import Hub, Connection
from .engine import Engine


class FileTree(QTreeView):
    fileDoubleClicked = Signal(str)

    def __init__(self, path: str) -> None:
        super().__init__()

        self.file_model = QFileSystemModel(self)
        self.file_model.setRootPath(path)

        self.setModel(self.file_model)

        self.setRootIndex(
            self.file_model.index(path)
        )

        for column in range(1, 4):
            self.hideColumn(column)
        self.header().hide()
        self.file_model.setNameFilters(["*.txt"])
        self.file_model.setNameFilterDisables(False)

        self.doubleClicked.connect(self._on_double_click)

    def _on_double_click(self, index: QModelIndex) -> None:
        path = self.file_model.filePath(index)

        if self.file_model.isDir(index):
            return

        self.fileDoubleClicked.emit(path)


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
        self.engine = engine

        self.setWindowTitle("Fly-in Visualizer")
        self.resize(1000, 700)
        self.splitter = QSplitter()
        self.setCentralWidget(self.splitter)

        self.file_tree = FileTree("./maps/")
        self.splitter.addWidget(self.file_tree)

        self.label = QLabel()
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.splitter.addWidget(self.label)
        self.

        self.file_tree.fileDoubleClicked.connect(self.load_map)

        self.splitter.setSizes([250, 750])

    def load_map(self, path: str) -> None:
        self.label.setText("Loading map...")
        result = self.engine.get_map(path)

        if isinstance(result, str):
            self.label.setText(result)

        else:
            ...
