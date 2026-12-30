env:
	@test -f .env || cp env.example .env

check-env:
	- PYTHONPATH=src uv run python scripts/check_env_example.py

requirements:
	- uv lock

install-requirements:
	- uv sync

dev:
	- rm -rf .venv
	- uv venv
	- uv sync

prod:
	- rm -rf .venv
	- uv venv
	- uv sync --no-dev

pre-commit:
	- pre-commit install

ruff:
	- uv run ruff check --fix

lint:
	- uv run ruff check src tests
	- uv run ruff format --check src tests
	- uv run mypy src
	- PYTHONPATH=src uv run lint-imports
	- PYTHONPATH=src uv run python scripts/check_env_example.py

test:
	- uv run coverage run -m pytest -v -s

coverage:
	- uv run coverage run -m pytest
	- uv run coverage report
	- uv run coverage html
	@echo "HTML report: htmlcov/index.html"

run:
	- PYTHONPATH=src uv run uvicorn main:app --reload --port 8000 --no-access-log

serve:
	- uv run gunicorn

worker:
	- PYTHONPATH=src uv run celery -A worker:worker worker -B -s /tmp/celerybeat-schedule -l info

migrate-up:
	- uv run alembic upgrade head

migrate-down:
	- uv run alembic downgrade -1

migrate-new:
	- uv run alembic revision --autogenerate -m "$(m)"

docker-up:
	- docker compose -f .build/docker-compose.dev.yml up -d --build

docker-down:
	- docker compose -f .build/docker-compose.dev.yml down
