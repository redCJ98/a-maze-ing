VENV   := .venv
PYTHON  = $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin/python,python3)

.PHONY: install run debug lint lint-strict build clean fclean

install:
	python3 -m venv $(VENV)
	$(VENV)/bin/python -m pip install --upgrade pip
	$(VENV)/bin/python -m pip install -e ".[dev]"

run:
	$(PYTHON) a_maze_ing.py config.txt

debug:
	$(PYTHON) -m pdb a_maze_ing.py config.txt

lint:
	$(PYTHON) -m flake8 .
	$(PYTHON) -m mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	$(PYTHON) -m flake8 .
	$(PYTHON) -m mypy mazegen --strict

build:
	rm -rf dist build *.egg-info
	$(PYTHON) -m build
	rm -f mazegen-*.whl mazegen-*.tar.gz
	cp dist/mazegen-* .

clean:
	find . -type d -name __pycache__ -not -path "./$(VENV)/*" -exec rm -rf {} +
	find . -type d -name .mypy_cache -not -path "./$(VENV)/*" -exec rm -rf {} +
	find . -type d -name .pytest_cache -not -path "./$(VENV)/*" -exec rm -rf {} +

fclean: clean
	rm -rf $(VENV) dist build *.egg-info