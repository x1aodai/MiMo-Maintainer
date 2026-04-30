from sqlalchemy.orm import Session
from .models import MaintenanceTask, TaskLog


def add_task_log(db: Session, task_id: int, message: str, level: str = "info", artifact_url: str | None = None) -> None:
    log = TaskLog(task_id=task_id, level=level, message=message, artifact_url=artifact_url)
    db.add(log)
    task = db.get(MaintenanceTask, task_id)
    if task:
        task.latest_log = message[:4000]
    db.commit()
