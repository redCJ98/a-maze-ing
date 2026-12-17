check-uv:
	@command -v uv >/dev/null 2>&1 || { \
		echo "uv is not installed. Install it with:"; \
		echo "  curl -LsSf https://astral.sh/uv/install.sh | sh"; \
		echo "or: python3 -m pip install --user uv"; \
		exit 1; }

install: check-uv
	uv sync

run: check-uv
	uv run python a_maze_ing.py config.txt

debug: check-uv
	uv run python -m pdb a_maze_ing.py config.txt

lint: check-uv
	uv run flake8 .
	uv run mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict: check-uv
	uv run flake8 .
	uv run mypy . --strict

build: check-uv
	rm -rf dist build *.egg-info
	uv build
	rm -f mazegen-*.whl mazegen-*.tar.gz
	cp dist/mazegen-* .

clean:
	find . -type d -name __pycache__ -not -path "./.venv/*" -exec rm -rf {} +
	find . -type d -name .mypy_cache -not -path "./.venv/*" -exec rm -rf {} +
	find . -type d -name .pytest_cache -not -path "./.venv/*" -exec rm -rf {} +

fclean: clean
	rm -rf .venv dist build *.egg-info uv.lock

.PHONY: install run debug lint lint-strict build clean fclean check-uv