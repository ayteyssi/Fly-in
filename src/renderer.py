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
    QWidget,
    QGraphicsSimpleTextItem
)
from PySide6.QtCore import (
    Qt,
    Signal,
    QModelIndex,
    QPointF,
    QObject,
    Property,
    QPropertyAnimation,
    QTimer
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QWheelEvent,
    QPen,
    QFont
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
        super().__init__()

        self.item = drone
        self._pos = drone.pos()

        self.queue: list[QPropertyAnimation] = []
        self.current_animation: QPropertyAnimation | None = None

    def get_pos(self) -> QPointF:
        return self._pos

    def set_pos(self, pos: QPointF) -> None:
        self._pos = pos

        if self.item is not None:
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
        if self.current_animation is not None:
            animation = self.current_animation
            self.current_animation = None

            try:
                animation.finished.disconnect(self.start_next)
            except (RuntimeError, TypeError):
                pass

            animation.stop()
            animation.deleteLater()

        for animation in self.queue:
            animation.stop()
            animation.deleteLater()

        self.queue.clear()


class Drone(QGraphicsEllipseItem):

    def __init__(self, id: str, start: Cell) -> None:

        super().__init__(-12, -12, 24, 24)

        self.id = id
        self.path: list[QPointF] = [start.center]
        self.index = 0

        self.setBrush(QColor("#ffffff"))
        self.setPen(QPen(QColor("#222222")))

        self.setZValue(1)

        self.setPos(start.center)

        self.id_label = QGraphicsSimpleTextItem(id, self)
        self.id_label.setBrush(QColor("#222222"))

        font = QFont()
        font.setPointSize(7)
        font.setBold(True)
        self.id_label.setFont(font)

        text_rect = self.id_label.boundingRect()
        self.id_label.setPos(
            -text_rect.width() / 2,
            -text_rect.height() / 2
        )

        self.animator = DroneAnimator(self)

    def add_position(self, position: QPointF | None) -> None:
        if position:
            self.path.append(position)
        else:
            self.path.append(self.path[-1])

    def go_at_turn(self, turn: int) -> None:
        self.animator.move_to(self.path[turn])


class Graph(QGraphicsView):

    simulation_finished = Signal()

    def __init__(
        self,
        drones: int,
        hubs: list[Hub],
        connections: list[Connection],
        movements: list[str]
    ) -> None:
        super().__init__()

        self.graphics_scene = QGraphicsScene(self)
        self.setScene(self.graphics_scene)

        self.set_rendering()

        self.solution = movements
        self.build_map(hubs, connections)
        self.set_drones(drones)

        self.simulation_timer = QTimer(self)
        self.simulation_timer.setInterval(200)
        self.simulation_timer.timeout.connect(self.simulation_step)

        self.simulation_running = False

        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )

        self.fitInView(
            self.graphics_scene.itemsBoundingRect(),
            Qt.AspectRatioMode.KeepAspectRatio
        )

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

        for i in range(drones, 0, -1):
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

    def simulation_step(self) -> None:
        if not self.simulation_running:
            return

        if self.actual_turn >= len(self.solution):
            self.simulation_timer.stop()
            self.simulation_running = False
            self.simulation_finished.emit()
            return

        self.move_forward()

    def run_simulation(self) -> None:
        if self.actual_turn >= len(self.solution):
            return

        self.simulation_running = True

        if not self.simulation_timer.isActive():
            self.simulation_timer.start()

    def pause_simulation(self) -> None:
        self.simulation_running = False
        self.simulation_timer.stop()

    def stop_simulation(self) -> None:
        self.simulation_running = False
        self.simulation_timer.stop()

        for drone in self.drones.values():
            drone.animator.stop_animations()

    def reset_simulation(self) -> None:
        self.simulation_running = False
        self.simulation_timer.stop()

        for drone in self.drones.values():
            drone.animator.stop_animations()
            drone.setPos(drone.path[0])
            drone.animator._pos = drone.path[0]

        self.actual_turn = 0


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
            self.graph.stop_simulation()

            self.play_button.setChecked(False)
            self.play_button.setText("▶")

            old_window = self.graph_window
            self.graph_is_active = False

            self.splitter.replaceWidget(1, self.label)
            old_window.deleteLater()

        self.label.setText("Loading map...")

        result = self.engine.get_map(path)

        if isinstance(result, str):
            self.label.setText(result)
            return

        self.graph_window = self.setup_graph_window(result)
        self.splitter.replaceWidget(1, self.graph_window)

        self.graph_is_active = True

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
        self.graph.simulation_finished.connect(self._simulation_finished)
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

        reset_button = QToolButton()
        reset_button.setText("↻")
        reset_button.clicked.connect(self.reset_simulation)

        self.play_button = QToolButton()
        self.play_button.setText("▶")
        self.play_button.setCheckable(True)
        self.play_button.clicked.connect(self.toggle_play)

        for button in (
                reset_button,
                step_back_button,
                self.play_button,
                step_forward_button):
            button.setFixedSize(40, 32)
            buttons.addWidget(button)

        graph_layout.addLayout(buttons)

        return graph_container

    def toggle_play(self) -> None:
        if self.play_button.isChecked():
            self.play_button.setText("⏸")
            self.graph.run_simulation()
        else:
            self.play_button.setText("▶")
            self.graph.pause_simulation()

    def _simulation_finished(self) -> None:
        self.play_button.setChecked(False)
        self.play_button.setText("▶")

    def reset_simulation(self) -> None:
        self.graph.reset_simulation()

        self.play_button.setChecked(False)
        self.play_button.setText("▶")
