.PHONY: backend frontend worker compose test clean zip

backend:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend:
	cd frontend && npm run dev

worker:
	cd backend && celery -A app.worker.celery_app.celery_app worker --loglevel=info

compose:
	docker compose up --build

test:
	cd backend && pytest -q

clean:
	rm -rf .mimo-workspace backend/mimo.db frontend/.next frontend/node_modules

zip:
	cd .. && zip -r mimo-maintainer.zip mimo-maintainer -x "*/node_modules/*" "*/.venv/*" "*/.next/*" "*.db"
