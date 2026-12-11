.PHONY: dev test build

dev:
	@trap 'kill 0' EXIT; \
	(cd backend && source .venv/bin/activate && uvicorn app.main:app --reload --port 8000) & \
	(cd frontend && npm run dev) & \
	wait

test:
	cd backend && source .venv/bin/activate && pytest -v && rm -f test_wattwise.db

build:
	cd frontend && npm run build
