import re
from dataclasses import dataclass
from urllib.parse import urlparse


def parse_github_repo_url(url: str) -> tuple[str, str]:
    raw = url.strip().removesuffix(".git")

    ssh_match = re.match(r"^git@github\.com:([^/]+)/([^/]+)$", raw)
    if ssh_match:
        return ssh_match.group(1), ssh_match.group(2)

    parsed = urlparse(raw)
    if parsed.netloc not in {"github.com", "www.github.com"}:
        raise ValueError("Only github.com repository URLs are supported")
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        raise ValueError("GitHub repository URL must look like https://github.com/{owner}/{repo}")
    return parts[0], parts[1]


@dataclass
class GitHubClient:
    token: str | None = None
    api_base: str | None = None

    def __post_init__(self) -> None:
        from ..config import get_settings

        settings = get_settings()
        self.token = self.token or settings.github_token
        self.api_base = (self.api_base or settings.github_api_base).rstrip("/")

    @property
    def headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def get_repository(self, owner: str, repo: str) -> dict:
        import httpx

        url = f"{self.api_base}/repos/{owner}/{repo}"
        with httpx.Client(timeout=30) as client:
            response = client.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()

    def list_open_issues(self, owner: str, repo: str, per_page: int = 20) -> list[dict]:
        import httpx

        url = f"{self.api_base}/repos/{owner}/{repo}/issues"
        params = {"state": "open", "per_page": per_page, "sort": "created", "direction": "desc"}
        with httpx.Client(timeout=30) as client:
            response = client.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()

    def create_pull_request(self, owner: str, repo: str, title: str, head: str, base: str, body: str) -> dict:
        import httpx

        url = f"{self.api_base}/repos/{owner}/{repo}/pulls"
        payload = {"title": title, "head": head, "base": base, "body": body}
        with httpx.Client(timeout=30) as client:
            response = client.post(url, headers=self.headers, json=payload)
            response.raise_for_status()
            return response.json()
