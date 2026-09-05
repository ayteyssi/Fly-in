from PySide6.QtWidgets import QApplication
from .zones import Hub, Connection
from .parsing import Parser, ParsingError
from .solving_algo import Solver


class Engine:
    def __init__(self) -> None:
        pass

    def start_app(self) -> None:
        from .renderer import VisualizerWindow
        app = QApplication()

        window = VisualizerWindow(self)
        window.show()

        app.exec()

    def get_map(self, path: str
                ) -> tuple[int, list[Hub], list[Connection], list[str]] | str:
        try:
            with open(path) as file:
                drones, seen_line = Parser.set_drones(file)
                hubs, connections = Parser.build_map(file, seen_line)

        except FileNotFoundError:
            return f"[ERROR] File '{path}' not found."
        except UnicodeDecodeError:
            return "[ERROR] Could not open file"
        except OSError as e:
            return f"[ERROR] {e} ({type(e).__name__})"

        except ParsingError as e:
            message = f"ERROR at line {e.line}: {e.msg}"
            if e.expected_format:
                message += f"\nExpected format: {e.expected_format}"
            return message
        except ValueError as e:
            return str(e)

        solver = Solver(drones, hubs, connections)
        solution = solver.solve_map()

        return drones, hubs, connections, solution
