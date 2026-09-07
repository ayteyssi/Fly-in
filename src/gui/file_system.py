from PySide6.QtWidgets import (
    QTreeView,
    QFileSystemModel
)
from PySide6.QtCore import (
    Signal,
    QModelIndex,
)


class FileTree(QTreeView):
    """Display a filtered tree view of map files."""
    fileDoubleClicked = Signal(str)

    def __init__(self, path: str) -> None:
        """Initialize the file tree for the given directory."""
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
        """Emit the selected file path when a file is double-clicked."""
        path = self.file_model.filePath(index)

        if self.file_model.isDir(index):
            return

        self.fileDoubleClicked.emit(path)
