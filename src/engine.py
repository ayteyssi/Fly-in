from .zones import Hub, Connection
from .parsing import Parser, ParsingError
from .solving_algo import Solver


class Engine:
    def __init__(self) -> None:
        pass

    def start_app(self) -> None:
        from .renderer import VisualizerWindow, QApplication
        app = QApplication()

        window = VisualizerWindow(self)
        window.show()

        app.exec()

    def get_map(self, path: str
                ) -> tuple[int, list[Hub], list[Connection], list[str]]:
        try:
            with open(path) as file:
                drones, seen_line = Parser.set_drones(file)
                hubs: list[Hub]
                connections: list[Connection]
                hubs, self.connections = Parser.build_map(file, seen_line)

        except FileNotFoundError:
            raise FileNotFoundError(f"[ERROR] File '{path}' not found.")
        except UnicodeDecodeError:
            raise ValueError("[ERROR] Could not open file")
        except OSError as e:
            raise OSError(f"[ERROR] {e} ({type(e).__name__})")

        except ParsingError as e:
            print(f"ERROR in line number {e.line}:", e.msg)
            print("Expected format:", e.expected_format)#Gérer None (pas de format)
        except ValueError as e:
            print(e)

        solver = Solver(drones, hubs, connections)
        solution = solver.solve_map()

        return drones, hubs, connections, solution
