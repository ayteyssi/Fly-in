from PySide6.QtWidgets import (
    QMainWindow,
    QSplitter,
    QTreeView,
    QGraphicsView,
    QFileSystemModel,
    QGraphicsEllipseItem,
    QLabel,
    QGraphicsScene,
    QGraphicsLineItem,
    QVBoxLayout,
    QHBoxLayout,
    QToolButton,
    QWidget
)
from PySide6.QtCore import (
    Qt,
    Signal,
    QModelIndex,
    QPointF,
    QObject,
    Property,
    QPropertyAnimation
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QWheelEvent,
    QPen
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


class Cell(QGraphicsEllipseItem):

    def __init__(self, hub: Hub) -> None:
        super().__init__(
            -25,
            -25,
            50,
            50
        )

        self.name = hub.name
        self.setPos(*[coordinate * 100 for coordinate in hub.coordinates])

        if hub.color:
            try:
                self.color = QColor(to_hex(hub.color))
            except ValueError:
                self.color = QColor(to_hex("grey"))
        self.setBrush(self.color)
        self.setPen(QColor(to_hex("white")))

        self.center = self.scenePos()


class Link(QGraphicsLineItem):

    def __init__(self, cell1: Cell, cell2: Cell) -> None:
        super().__init__()
        self.setPen(QColor("#6D6D6D"))

        self.setZValue(-1)

        a = cell1.scenePos()
        b = cell2.scenePos()

        self.setLine(
            a.x(),
            a.y(),
            b.x(),
            b.y()
        )

        pen = QPen(QColor("#6D6D6D"), 2.0)
        self.setPen(pen)


class DroneAnimator(QObject):

    def __init__(self, drone: QGraphicsEllipseItem) -> None:
        super().__init__(None)
        self.item = drone
        self._pos = drone.pos()
        self.queue: list[QPropertyAnimation] = list()
        self.current_animation = None

    def get_pos(self) -> QPointF:
        return self._pos

    def set_pos(self, pos: QPointF) -> None:
        self._pos = pos
        self.item.setPos(pos)

    pos = Property(QPointF, get_pos, set_pos)

    def move_to(
        self,
        target: QPointF,
        duration: int = 200,
    ) -> None:
        animation = QPropertyAnimation(self, b"pos")
        animation.setEndValue(target)
        animation.setDuration(duration)

        self.queue.append(animation)

        if self.current_animation is None:
            self.start_next()

    def start_next(self) -> None:
        if not self.queue:
            self.current_animation = None
            return

        animation = self.queue.pop(0)

        animation.setStartValue(self.pos)
        self.current_animation = animation

        animation.finished.connect(self.start_next)
        animation.start()

    def stop_animations(self) -> None:
        self.queue = list()


class Drone(QGraphicsEllipseItem):

    def __init__(self, id: str, start: Cell) -> None:

        super().__init__(-12, -12, 24, 24)

        self.id = id
        self.path: list[QPointF] = [start.center]

        self.setBrush(QColor("#ffffff"))
        self.setPen(QPen(QColor("#222222")))

        self.setZValue(1)

        self.setPos(start.center)

        self.animator = DroneAnimator(self)

    def add_position(self, position: QPointF | None) -> None:
        if position:
            self.path.append(position)
        else:
            self.path.append(self.path[-1])

    def go_at_turn(self, turn: int) -> None:
        self.animator.move_to(self.path[turn])


class Graph(QGraphicsView):

    def __init__(self,
                 drones: int,
                 hubs: list[Hub],
                 connections: list[Connection],
                 movements: list[str]) -> None:
        super().__init__()

        self.graphics_scene = QGraphicsScene(self)
        self.setScene(self.graphics_scene)

        self.set_rendering()

        self.solution = movements
        self.build_map(hubs, connections)
        self.set_drones(drones)

        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )

        self.fitInView(self.graphics_scene.itemsBoundingRect(),
                       Qt.AspectRatioMode.KeepAspectRatio)

        self.zoom = 1.0

    def wheelEvent(self, event: QWheelEvent) -> None:
        factor = 1.15

        if event.angleDelta().y() > 0:
            new_zoom = self.zoom * factor
        else:
            new_zoom = self.zoom / factor

        if new_zoom < 0.7:
            new_zoom = 0.7
        if new_zoom > 10.0:
            new_zoom = 10.0

        factor = new_zoom / self.zoom

        self.scale(factor, factor)
        self.zoom = new_zoom

    def set_rendering(self) -> None:
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        self.setBackgroundBrush(QColor("#181a1b"))

        self.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

    def build_map(self,
                  hubs: list[Hub],
                  connections: list[Connection]) -> None:
        self.cells: dict[str, Cell] = dict()
        self.links: list[Link] = list()

        for hub in hubs:
            new_cell = Cell(hub)
            self.cells[hub.name] = new_cell
            self.graphics_scene.addItem(new_cell)
            if hub.start is True:
                self.start = new_cell

        for connection in connections:
            new_connection = Link(
                self.cells[connection.connected[0]],
                self.cells[connection.connected[1]]
            )
            self.links.append(new_connection)
            self.graphics_scene.addItem(new_connection)

    def set_drones(self, drones: int) -> None:
        self.drones: dict[str, Drone] = dict()
        self.actual_turn = 0

        for i in range(1, drones + 1):
            new_drone = Drone(f"D{i}", self.start)
            self.drones[f"D{i}"] = new_drone
            self.graphics_scene.addItem(new_drone)

        def get_point(location: str) -> QPointF:
            if '-' in location:
                cell1, cell2 = location.split('-')
                return ((self.cells[cell1].center + self.cells[cell2].center)
                        / 2)
            return self.cells[location].center

        for moves in self.solution:
            turn = moves.split()
            moved = set()
            for action in turn:
                drone, location = action.split('-', maxsplit=1)
                moved.add(drone)
                self.drones[drone].add_position(get_point(location))

            for drone in self.drones.values():
                if drone.id not in moved:
                    drone.add_position(None)

    def move_forward(self) -> None:
        if self.actual_turn < len(self.solution):
            self.actual_turn += 1
            for drone in self.drones.values():
                drone.go_at_turn(self.actual_turn)

    def move_backward(self) -> None:
        if self.actual_turn > 0:
            self.actual_turn -= 1
            for drone in self.drones.values():
                drone.go_at_turn(self.actual_turn)

    def run_simulation(self) -> None:
        for _ in range(self.actual_turn, len(self.solution)):
            self.move_forward()

    def stop_simulation(self) -> None:
        for drone in self.drones.values():
            drone.animator.stop_animations()


class VisualizerWindow(QMainWindow):

    def __init__(self,
                 engine: Engine) -> None:
        super().__init__()
        self.engine = engine

        self.setWindowTitle("Fly-in Visualizer")
        self.resize(1600, 900)
        self.splitter = QSplitter()
        self.setCentralWidget(self.splitter)

        self.file_tree = FileTree("./maps/")
        self.splitter.addWidget(self.file_tree)

        self.label = QLabel()
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.splitter.addWidget(self.label)

        self.graph_is_active: bool = False

        self.file_tree.fileDoubleClicked.connect(self.load_map)

        self.splitter.setSizes([250, 750])

    def load_map(self, path: str) -> None:
        if self.graph_is_active:
            self.replace_widget(self.graph_window, self.label)
            self.graph_is_active = False

        self.label.setText("Loading map...")
        result = self.engine.get_map(path)

        if isinstance(result, str):
            self.label.setText(result)

        else:
            self.graph_window: QWidget = self.setup_graph_window(result)
            self.replace_widget(self.label, self.graph_window)
            self.graph_is_active = True

    def replace_widget(self,
                       actual: QLabel | QWidget,
                       new: QLabel | QWidget) -> None:
        sizes = self.splitter.sizes()
        actual.setParent(None)
        if isinstance(actual, Graph):
            actual.deleteLater()

        self.splitter.insertWidget(1, new)
        self.splitter.setSizes(sizes)

    def setup_graph_window(self,
                           params: tuple[int,
                                         list[Hub],
                                         list[Connection],
                                         list[str]]
                           ) -> QWidget:
        graph_container = QWidget()
        graph_layout = QVBoxLayout(graph_container)
        graph_layout.setContentsMargins(10, 10, 10, 10)

        self.graph = Graph(*params)
        graph_layout.addWidget(self.graph)

        buttons = QHBoxLayout()
        buttons.setAlignment(Qt.AlignmentFlag.AlignCenter)
        buttons.setSpacing(40)

        step_back_button = QToolButton()
        step_back_button.setText("|◀")
        step_back_button.clicked.connect(self.graph.move_backward)

        step_forward_button = QToolButton()
        step_forward_button.setText("▶|")
        step_forward_button.clicked.connect(self.graph.move_forward)

        self.play_button = QToolButton()
        self.play_button.setText("▶")
        self.play_button.setCheckable(True)
        self.play_button.clicked.connect(self.toggle_play)

        for button in (
                step_back_button,
                self.play_button,
                step_forward_button):
            button.setFixedSize(40, 32)
            buttons.addWidget(button)

        graph_layout.addLayout(buttons)

        return graph_container

    def toggle_play(self) -> None:
        self.play_button.setText("⏸" if self.play_button.isChecked() else "▶")

        if self.play_button.isChecked():
            self.graph.run_simulation()
        else:
            self.graph.stop_simulation()
