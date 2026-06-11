.PHONY: lint format typecheck test validate install-dev

lint:
	ruff check local_ci_bridge/ tests/

format:
	ruff format local_ci_bridge/ tests/

typecheck:
	mypy local_ci_bridge/

test:
	pytest tests/ -v

validate: lint typecheck test

install-dev:
	pip install -r requirements.txt -r requirements-dev.txt