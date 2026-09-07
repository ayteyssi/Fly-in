from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsLineItem,
    QGraphicsSimpleTextItem
)
from PySide6.QtCore import (
    QPointF,
    QObject,
    Property,
    QPropertyAnimation
)
from PySide6.QtGui import (
    QColor,
    QPen,
    QFont
)
from matplotlib.colors import to_hex
from ..zones import Hub


class Cell(QGraphicsEllipseItem):
    """Represent a hub as a graphical cell in the map."""

    def __init__(self, hub: Hub) -> None:
        """Initialize a graphical cell from a hub."""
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
    """Represent a connection between two graphical cells."""

    def __init__(self, cell1: Cell, cell2: Cell) -> None:
        """Initialize a link between two cells."""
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
    """Animate a drone through a sequence of positions."""

    def __init__(self, drone: QGraphicsEllipseItem) -> None:
        """Initialize the animator for a graphical drone."""
        super().__init__()

        self.item = drone
        self._pos = drone.pos()

        self.queue: list[QPropertyAnimation] = []
        self.current_animation: QPropertyAnimation | None = None

    def get_pos(self) -> QPointF:
        """Return the current position of the animated drone."""

        return self._pos

    def set_pos(self, pos: QPointF) -> None:
        """Set the drone position and update the graphical item."""

        self._pos = pos

        if self.item is not None:
            self.item.setPos(pos)

    pos = Property(QPointF, get_pos, set_pos)

    def move_to(
        self,
        target: QPointF,
        duration: int = 250,
    ) -> None:
        """Queue an animation moving the drone to a target position."""

        animation = QPropertyAnimation(self, b"pos")
        animation.setEndValue(target)
        animation.setDuration(duration)

        self.queue.append(animation)

        if self.current_animation is None:
            self.start_next()

    def start_next(self) -> None:
        """Start the next queued animation, if one is available."""

        if not self.queue:
            self.current_animation = None
            return

        animation = self.queue.pop(0)

        animation.setStartValue(self.pos)
        self.current_animation = animation

        animation.finished.connect(self.start_next)
        animation.start()

    def stop_animations(self) -> None:
        """Stop and clear all active and queued animations."""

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
    """Represent a drone and its movement path on the map."""

    def __init__(self, id: str, start: Cell) -> None:
        """Initialize a drone at the specified starting cell."""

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
        """Append a position to the drone's movement path."""

        if position:
            self.path.append(position)
        else:
            self.path.append(self.path[-1])

    def go_at_turn(self, turn: int) -> None:
        """Move the drone to its position at the specified turn."""

        self.animator.move_to(self.path[turn])
