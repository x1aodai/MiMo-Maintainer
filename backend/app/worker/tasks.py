from ..database import SessionLocal
from ..services.orchestrator import run_maintenance_task
from .celery_app import celery_app


@celery_app.task(name="mimo_maintainer.run_task")
def run_task_async(task_id: int) -> None:
    db = SessionLocal()
    try:
        run_maintenance_task(db, task_id)
    finally:
        db.close()
