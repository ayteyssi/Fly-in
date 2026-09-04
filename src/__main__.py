from .engine import Engine


def main() -> None:
    engine = Engine()
    engine.start_app()


if __name__ == "__main__":
    main()
    #from .zones import Hub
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
