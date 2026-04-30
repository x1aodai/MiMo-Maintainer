from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Issue, Repository
from ..schemas import CollectResponse, IssueOut, RepositoryCollectRequest, RepositoryOut
from ..services.github_client import GitHubClient, parse_github_repo_url

router = APIRouter(tags=["repositories"])


@router.post("/repositories/collect", response_model=CollectResponse)
def collect_issues(payload: RepositoryCollectRequest, db: Session = Depends(get_db)) -> CollectResponse:
    try:
        owner, name = parse_github_repo_url(str(payload.repo_url))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    client = GitHubClient()
    repo_meta = client.get_repository(owner, name)
    issues = client.list_open_issues(owner, name, per_page=payload.limit)

    repo_url = f"https://github.com/{owner}/{name}"
    repo = db.scalar(select(Repository).where(Repository.url == repo_url))
    if repo is None:
        repo = Repository(
            url=repo_url,
            owner=owner,
            name=name,
            default_branch=repo_meta.get("default_branch"),
        )
        db.add(repo)
        db.flush()
    else:
        repo.default_branch = repo_meta.get("default_branch") or repo.default_branch

    saved_issues: list[Issue] = []
    for item in issues:
        issue_number = int(item["number"])
        existing = db.scalar(
            select(Issue).where(Issue.repo_id == repo.id, Issue.github_issue_number == issue_number)
        )
        labels = ",".join(label.get("name", "") for label in item.get("labels", []))
        if existing is None:
            existing = Issue(
                repo_id=repo.id,
                github_issue_number=issue_number,
                title=item.get("title") or "",
                body=item.get("body") or "",
                state=item.get("state") or "open",
                labels=labels,
                html_url=item.get("html_url"),
                is_pull_request="pull_request" in item,
            )
            db.add(existing)
        else:
            existing.title = item.get("title") or ""
            existing.body = item.get("body") or ""
            existing.state = item.get("state") or "open"
            existing.labels = labels
            existing.html_url = item.get("html_url")
            existing.is_pull_request = "pull_request" in item
        if "pull_request" not in item:
            saved_issues.append(existing)

    db.commit()
    db.refresh(repo)
    for issue in saved_issues:
        db.refresh(issue)

    return CollectResponse(repository=repo, issues=saved_issues)


@router.get("/repositories", response_model=list[RepositoryOut])
def list_repositories(db: Session = Depends(get_db)) -> list[Repository]:
    return list(db.scalars(select(Repository).order_by(Repository.created_at.desc())).all())


@router.get("/repositories/{repo_id}/issues", response_model=list[IssueOut])
def list_repository_issues(repo_id: int, db: Session = Depends(get_db)) -> list[Issue]:
    repo = db.get(Repository, repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    return list(
        db.scalars(
            select(Issue)
            .where(Issue.repo_id == repo_id, Issue.is_pull_request.is_(False))
            .order_by(Issue.github_issue_number.desc())
        ).all()
    )
