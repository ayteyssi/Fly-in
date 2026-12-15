VENV = .venv

PYTHON := ${VENV}/bin/python3

check_uv:
	@command -v uv >/dev/null 2>&1 || { \
		echo "Error: uv is not installed."; \
		echo "Install it with: pip install uv"; \
		exit 1; \
	}

install: check_uv
	uv sync

run: check_uv ${VENV}
	uv run ${PYTHON} -m src

debug: check_uv ${VENV}
	uv run python -m pdb src

clean:
	@rm -rf src/*cache* llm_sdk/llm_sdk/*cache* .*cache* src/gui/*cache*

fclean: clean
	rm -rf ${VENV}

lint:
	mypy src --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs
	flake8 src

.PHONY: check_uv install run debug clean fclean lint
