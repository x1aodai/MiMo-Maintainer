from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class AuthorizationDecision:
    allowed: bool
    reason: str
    repo: str


class AuthorizationGate:
    """Decides whether a repository may be cloned, tested, patched, or written."""

    def __init__(
        self,
        authorized_repos: str | Iterable[str] | None = None,
        require_authorized_repo: bool | None = None,
        allow_wildcard_authorized_repos: bool | None = None,
    ) -> None:
        settings = None
        if authorized_repos is None:
            from ..config import get_settings

            settings = get_settings()
        self.require_authorized_repo = (
            settings.require_authorized_repo
            if require_authorized_repo is None and settings
            else (True if require_authorized_repo is None else require_authorized_repo)
        )
        self.allow_wildcard_authorized_repos = (
            settings.allow_wildcard_authorized_repos
            if allow_wildcard_authorized_repos is None and settings
            else (False if allow_wildcard_authorized_repos is None else allow_wildcard_authorized_repos)
        )
        source = settings.authorized_repos if authorized_repos is None and settings else authorized_repos
        self.authorized_repos = self._parse_repos(source)

    def is_authorized(self, owner: str, repo: str) -> AuthorizationDecision:
        target = self._normalize(f"{owner}/{repo}")
        if not self.require_authorized_repo:
            return AuthorizationDecision(True, "authorization gate disabled by configuration", target)

        if target in self.authorized_repos:
            return AuthorizationDecision(True, "repository is explicitly allowlisted", target)

        owner_wildcard = f"{owner.lower()}/*"
        if owner_wildcard in self.authorized_repos:
            if self.allow_wildcard_authorized_repos:
                return AuthorizationDecision(True, "owner wildcard is enabled and allowlisted", target)
            return AuthorizationDecision(False, "owner wildcard is configured but disabled by default", target)

        if "*" in self.authorized_repos:
            if self.allow_wildcard_authorized_repos:
                return AuthorizationDecision(True, "global wildcard is enabled", target)
            return AuthorizationDecision(False, "global wildcard is configured but disabled by default", target)

        return AuthorizationDecision(
            False,
            "repository is not authorized; set AUTHORIZED_REPOS or install the GitHub App before running tasks",
            target,
        )

    def ensure_authorized(self, owner: str, repo: str) -> AuthorizationDecision:
        decision = self.is_authorized(owner, repo)
        if not decision.allowed:
            raise PermissionError(f"Unauthorized repository {decision.repo}: {decision.reason}")
        return decision

    def _parse_repos(self, value: str | Iterable[str]) -> set[str]:
        if isinstance(value, str):
            items = value.split(",")
        else:
            items = list(value)
        return {self._normalize(item) for item in items if item and item.strip()}

    @staticmethod
    def _normalize(value: str) -> str:
        return value.strip().strip("/").lower()
