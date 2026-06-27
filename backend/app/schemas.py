from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl


class RepositoryCollectRequest(BaseModel):
    repo_url: HttpUrl | str
    limit: int = Field(default=20, ge=1, le=100)


class RepositoryOut(BaseModel):
    id: int
    url: str
    owner: str
    name: str
    default_branch: str | None
    local_path: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class IssueOut(BaseModel):
    id: int
    repo_id: int
    github_issue_number: int
    title: str
    body: str | None
    state: str
    labels: str | None
    html_url: str | None
    is_pull_request: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CollectResponse(BaseModel):
    repository: RepositoryOut
    issues: list[IssueOut]


class TaskCreateRequest(BaseModel):
    repo_id: int
    issue_id: int
    create_pr: bool = False
    override_commands: list[str] | None = None


class TaskOut(BaseModel):
    id: int
    repo_id: int
    issue_id: int
    status: str
    create_pr: bool
    branch_name: str | None
    attempts: int
    prompt_tokens: int
    completion_tokens: int
    elapsed_ms: int
    latest_log: str | None
    test_result: str | None
    patch_path: str | None
    pr_url: str | None
    commit_sha: str | None
    override_commands: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskLogOut(BaseModel):
    id: int
    task_id: int
    level: str
    message: str
    artifact_url: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class LLMCallLogOut(BaseModel):
    id: int
    task_id: int
    provider: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    elapsed_ms: int
    request_preview: str | None
    response_preview: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskDetailOut(TaskOut):
    logs: list[TaskLogOut] = []
    call_logs: list[LLMCallLogOut] = []
