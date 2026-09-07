from PySide6.QtWidgets import (
    QGraphicsView,
    QLabel,
    QGraphicsScene
)
from PySide6.QtCore import (
    Qt,
    Signal,
    QPointF,
    QTimer
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QWheelEvent,
    QResizeEvent
)
from ..zones import Hub, Connection
from .graph_elements import Cell, Link, Drone


class Graph(QGraphicsView):
    """Display the map and animate drones through their movements."""

    simulation_finished = Signal()
    turn_changed = Signal(int, int)

    def __init__(
        self,
        drones: int,
        hubs: list[Hub],
        connections: list[Connection],
        movements: list[str]
    ) -> None:
        """Initialize the graph with hubs, connections, and movements."""

        super().__init__()

        self.graphics_scene = QGraphicsScene(self)
        self.setScene(self.graphics_scene)

        self.set_rendering()

        self.solution = movements
        self.build_map(hubs, connections)
        self.set_drones(drones)

        self.turn_label = QLabel(self)
        self.turn_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.turn_label.setStyleSheet("""
            QLabel {
                color: #B8B8B8;
                background-color: rgba(24, 26, 27, 220);
                padding: 6px 12px;
                border-radius: 4px;
                font-weight: bold;
            }
        """)

        self.turn_changed.connect(self.update_turn_label)

        self.update_turn_label(
            self.actual_turn,
            len(self.solution)
        )

        self.simulation_timer = QTimer(self)
        self.simulation_timer.setInterval(250)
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
        """Zoom the graph view according to the mouse wheel direction."""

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

    def update_turn_label(self, turn: int, total: int) -> None:
        """Update the turn indicator with the current simulation progress."""

        self.turn_label.setText(f"Turn {turn} / {total}")
        self.position_turn_label()

    def position_turn_label(self) -> None:
        """Position the turn indicator in the bottom-right corner."""

        margin = 10

        size = self.turn_label.sizeHint()

        self.turn_label.setGeometry(
            self.viewport().width() - size.width() - margin,
            self.viewport().height() - size.height() - margin,
            size.width(),
            size.height()
        )

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Reposition the turn indicator when the view is resized."""

        super().resizeEvent(event)
        self.position_turn_label()

    def set_rendering(self) -> None:
        """Configure rendering options and the graph background."""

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
        """Create graphical cells and links from the map definition."""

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
        """Create drones and build their movement paths."""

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
        """Advance the simulation by one turn."""

        if self.actual_turn < len(self.solution):
            self.actual_turn += 1
            for drone in self.drones.values():
                drone.go_at_turn(self.actual_turn)

            self.turn_changed.emit(
                self.actual_turn,
                len(self.solution)
            )

    def move_backward(self) -> None:
        """Move the simulation back by one turn."""

        if self.actual_turn > 0:
            self.actual_turn -= 1
            for drone in self.drones.values():
                drone.go_at_turn(self.actual_turn)

            self.turn_changed.emit(
                self.actual_turn,
                len(self.solution)
            )

    def simulation_step(self) -> None:
        """Advance the simulation timer by one step."""

        if not self.simulation_running:
            return

        if self.actual_turn >= len(self.solution):
            self.simulation_timer.stop()
            self.simulation_running = False
            self.simulation_finished.emit()
            return

        self.move_forward()

    def run_simulation(self) -> None:
        """Start or resume automatic simulation playback."""

        if self.actual_turn >= len(self.solution):
            return

        self.simulation_running = True

        if not self.simulation_timer.isActive():
            self.simulation_timer.start()

    def pause_simulation(self) -> None:
        """Pause automatic simulation playback."""

        self.simulation_running = False
        self.simulation_timer.stop()

    def stop_simulation(self) -> None:
        """Stop simulation playback and cancel drone animations."""

        self.simulation_running = False
        self.simulation_timer.stop()

        for drone in self.drones.values():
            drone.animator.stop_animations()

    def reset_simulation(self) -> None:
        """Stop the simulation and return all drones to their start."""

        self.simulation_running = False
        self.simulation_timer.stop()

        for drone in self.drones.values():
            drone.animator.stop_animations()
            drone.setPos(drone.path[0])
            drone.animator._pos = drone.path[0]

        self.actual_turn = 0

        self.turn_changed.emit(
            self.actual_turn,
            len(self.solution)
        )
