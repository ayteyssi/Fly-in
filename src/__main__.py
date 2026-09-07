try:
    from .engine import Engine
except ModuleNotFoundError:
    print("[ERROR] Please run 'make install' command to install "
          "all dependencies in your environnement")
    exit()


def main() -> None:
    engine = Engine()
    engine.start_app()


if __name__ == "__main__":
    main()
