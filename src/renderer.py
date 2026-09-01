from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QSplitter,
    QTreeView,
    QGraphicsView
)
from PySide6.QtWidgets import QFileSystemModel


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


class VisualizerWindow(QMainWindow):

    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle("Fly-in Visualizer")
        self.resize(1000, 700)
        splitter = QSplitter()
        self.setCentralWidget(splitter)

        self.file_tree = FileTree("./maps/")
        splitter.addWidget(self.file_tree)
        splitter.addWidget(QGraphicsView())

        splitter.setSizes([250, 750])


if __name__ == "__main__":
    app = QApplication()

    window = VisualizerWindow()
    window.show()

    app.exec()
