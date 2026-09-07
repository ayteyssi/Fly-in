from PySide6.QtWidgets import QApplication
from .zones import Hub, Connection
from .parsing import Parser, ParsingError
from .solving_algo import Solver


class Engine:
    """Manage application startup and map loading."""

    def start_app(self) -> None:
        """Start the application and display the visualizer window."""
        from .gui.renderer import VisualizerWindow
        self.app = QApplication()

        self.window = VisualizerWindow(self)
        self.window.show()

        self.app.exec()

    def get_map(self, path: str
                ) -> tuple[int, list[Hub], list[Connection], list[str]] | str:
        """Load, parse, and solve a map from a file.

        Args:
            path: Path to the map file to load.

        Returns: A tuple containing the number of drones, the map hubs,
                 the map connections, and the computed solution, or an error
                 message if the file cannot be loaded, parsed, or solved.
        """

        try:
            with open(path) as file:
                drones, seen_line = Parser.set_drones(file)
                hubs, connections = Parser.build_map(file, seen_line)

            solver = Solver(drones, hubs, connections)
            solution = solver.solve_map()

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

        for i in range(0, len(solution)):
            if not solution[i]:
                solution = solution[:i]
                break
        print()
        print("========", path.split('/')[-1], "========")
        print()
        for turn in solution:
            print(turn)

        return drones, hubs, connections, solution
