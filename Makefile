PYTHON ?= python3
PORT_API ?= 8841
PORT_PORTAL ?= 8842

.PHONY: install demo test lint format ci api portal docker-build docker-up

install:
	$(PYTHON) -m pip install -e ".[dev]"

demo:
	$(PYTHON) -m quarterdeck demo

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check src tests
	$(PYTHON) -m ruff format --check src tests

format:
	$(PYTHON) -m ruff check --fix src tests
	$(PYTHON) -m ruff format src tests

ci: lint test

api:
	$(PYTHON) -m uvicorn quarterdeck.api.app:app --host 127.0.0.1 --port $(PORT_API)

portal:
	STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
	$(PYTHON) -m streamlit run src/quarterdeck/portal/streamlit_app.py \
		--server.port $(PORT_PORTAL) --server.address 127.0.0.1 --server.headless true

docker-build:
	docker compose build

docker-up:
	docker compose up --build
