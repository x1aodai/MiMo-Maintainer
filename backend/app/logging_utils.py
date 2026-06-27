from sqlalchemy.orm import Session

from .models import MaintenanceTask, TaskLog
from .security.secret_redactor import SecretRedactor


def add_task_log(db: Session, task_id: int, message: str, level: str = "info", artifact_url: str | None = None) -> None:
    safe_message = SecretRedactor().redact(message)
    log = TaskLog(task_id=task_id, level=level, message=safe_message, artifact_url=artifact_url)
    db.add(log)
    task = db.get(MaintenanceTask, task_id)
    if task:
        task.latest_log = safe_message[:4000]
    db.commit()
