VENV = .venv

PYTHON := ${VENV}/bin/python3

ARGS ?= "./maps/challenger/01_the_impossible_dream.txt"

check_uv:
	@command -v uv >/dev/null 2>&1 || { \
		echo "Error: uv is not installed."; \
		echo "Install it with: pip install uv"; \
		exit 1; \
	}

install: check_uv
	uv sync

run: check_uv ${VENV}
	uv run ${PYTHON} -m src ${ARGS}

debug: check_uv ${VENV}
	uv run python -m pdb src ${ARGS}

clean:
	@rm -rf src/*cache* llm_sdk/llm_sdk/*cache* .*cache*

fclean: clean
	rm -rf .venv

lint:
	mypy src --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs
	flake8 src
