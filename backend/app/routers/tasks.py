import json

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..config import get_settings
from ..database import SessionLocal, get_db
from ..models import Issue, MaintenanceTask, Repository, TaskLog
from ..schemas import TaskCreateRequest, TaskDetailOut, TaskLogOut, TaskOut
from ..security.authorization import AuthorizationGate
from ..services.orchestrator import run_maintenance_task

router = APIRouter(tags=["tasks"])
settings = get_settings()


def _run_task_in_new_session(task_id: int) -> None:
    db = SessionLocal()
    try:
        run_maintenance_task(db, task_id)
    finally:
        db.close()


@router.post("/tasks", response_model=TaskOut)
def create_task(
    payload: TaskCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> MaintenanceTask:
    repo = db.get(Repository, payload.repo_id)
    issue = db.get(Issue, payload.issue_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    if not issue or issue.repo_id != repo.id:
        raise HTTPException(status_code=404, detail="Issue not found in repository")
    try:
        AuthorizationGate().ensure_authorized(repo.owner, repo.name)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    task = MaintenanceTask(
        repo_id=repo.id,
        issue_id=issue.id,
        create_pr=payload.create_pr,
        override_commands=json.dumps(payload.override_commands or [], ensure_ascii=False),
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    if settings.use_celery:
        from ..worker.tasks import run_task_async

        run_task_async.delay(task.id)
    else:
        background_tasks.add_task(_run_task_in_new_session, task.id)

    return task


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(db: Session = Depends(get_db)) -> list[MaintenanceTask]:
    return list(db.scalars(select(MaintenanceTask).order_by(MaintenanceTask.created_at.desc())).all())


@router.get("/tasks/{task_id}", response_model=TaskDetailOut)
def get_task(task_id: int, db: Session = Depends(get_db)) -> MaintenanceTask:
    task = (
        db.execute(
            select(MaintenanceTask)
            .where(MaintenanceTask.id == task_id)
            .options(joinedload(MaintenanceTask.logs), joinedload(MaintenanceTask.call_logs))
        )
        .unique()
        .scalar_one_or_none()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/tasks/{task_id}/logs", response_model=list[TaskLogOut])
def get_task_logs(task_id: int, db: Session = Depends(get_db)) -> list[TaskLog]:
    task = db.get(MaintenanceTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return list(db.scalars(select(TaskLog).where(TaskLog.task_id == task_id).order_by(TaskLog.created_at.asc())).all())


@router.get("/artifacts/{task_id}/{filename}")
def get_artifact(task_id: int, filename: str) -> FileResponse:
    if "/" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid artifact filename")
    base = (settings.artifacts_dir / f"task-{task_id}").resolve()
    path = (base / filename).resolve()
    if not str(path).startswith(str(base)) or not path.exists():
        raise HTTPException(status_code=404, detail="Artifact not found")
    return FileResponse(path=str(path), filename=filename)
