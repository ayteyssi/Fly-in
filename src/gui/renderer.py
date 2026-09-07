from PySide6.QtWidgets import (
    QMainWindow,
    QSplitter,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QToolButton,
    QWidget,
)
from PySide6.QtCore import (
    Qt
)
from ..zones import Hub, Connection
from ..engine import Engine
from .graph import Graph
from .file_system import FileTree


class VisualizerWindow(QMainWindow):
    """Provide the main window for the Fly-in visualizer."""

    def __init__(self,
                 engine: Engine) -> None:
        """Initialize the visualizer window with an engine."""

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
        """Load and display the map located at the given path."""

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

        self.graph_window: QWidget = self.setup_graph_window(result)
        self.splitter.replaceWidget(1, self.graph_window)

        self.graph_is_active = True

    def setup_graph_window(self,
                           params: tuple[int,
                                         list[Hub],
                                         list[Connection],
                                         list[str]]
                           ) -> QWidget:
        """Create the graph widget and its simulation controls."""

        graph_container = QWidget()
        graph_layout = QVBoxLayout(graph_container)
        graph_layout.setContentsMargins(10, 10, 10, 10)

        self.graph = Graph(*params)
        self.graph.simulation_finished.connect(self.simulation_finished)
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
        """Toggle between playing and pausing the simulation."""

        if self.play_button.isChecked():
            self.play_button.setText("⏸")
            self.graph.run_simulation()
        else:
            self.play_button.setText("▶")
            self.graph.pause_simulation()

    def simulation_finished(self) -> None:
        """Reset the play button when the simulation finishes."""

        self.play_button.setChecked(False)
        self.play_button.setText("▶")

    def reset_simulation(self) -> None:
        """Reset the graph simulation and play button."""

        self.graph.reset_simulation()

        self.play_button.setChecked(False)
        self.play_button.setText("▶")
