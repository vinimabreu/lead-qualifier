.PHONY: install test lint fmt demo docker clean

install:
	python -m venv .venv
	.venv/bin/pip install -U pip
	.venv/bin/pip install -e ".[dev]"

test:
	.venv/bin/pytest

lint:
	.venv/bin/ruff check .

fmt:
	.venv/bin/ruff format .

demo:
	.venv/bin/python examples/demo.py

docker:
	docker build -t lead-qualifier .

clean:
	rm -rf .venv .pytest_cache .ruff_cache *.egg-info src/*.egg-info
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
