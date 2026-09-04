from .engine import Engine
from .parsing import ParsingError
from sys import argv# à enlever hein


def main() -> None:
    file = argv[1]
    try:
        engine = Engine(file)

    except FileNotFoundError:
        raise FileNotFoundError(f"[ERROR] File '{file}' not found.")
    except UnicodeDecodeError:
        raise ValueError("[ERROR] Could not open file")
    except OSError as e:
        raise OSError(f"[ERROR] {e} ({type(e).__name__})")

    except ParsingError as e:
        print(f"ERROR in line number {e.line}:", e.msg)
        print("Expected format:", e.expected_format)
    except ValueError as e:
        print(e)
    else:
        # print(engine.connections)
        engine.start_app()


if __name__ == "__main__":
    main()
    # from .zones import Hub
    # from pydantic import ValidationError

    # class Test(dict):
    #     name: str
    #     coordinates: tuple[int, int]

    # att = Test(**{"name": "", "coordinates": (0, 0)})
    # try:
    #     ex = Hub(**att)
    #     print(ex)
    # except ValidationError as e:
    #     print(e.errors()[0]["loc"][0] == "name")
