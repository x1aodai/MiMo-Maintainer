from __future__ import annotations

import json
import re
from pathlib import Path
from sqlalchemy.orm import Session
from ..models import Issue
from .git_ops import GitService
from .llm_client import LLMClient
from .prompt_builder import build_fix_prompt
from .repo_analyzer import RepoAnalysis


class AgentPatchError(RuntimeError):
    pass


class CodingAgent:
    def __init__(self) -> None:
        self.llm = LLMClient()
        self.git = GitService()

    def generate_and_apply_patch(
        self,
        db: Session,
        task_id: int,
        repo_path: Path,
        issue: Issue,
        analysis: RepoAnalysis,
        retry_log: str | None = None,
    ) -> tuple[str, dict]:
        messages = build_fix_prompt(issue, analysis, retry_log=retry_log)
        response = self.llm.chat(messages=messages, task_id=task_id, db=db)
        data = self._parse_json_response(response.content)
        patch_text = data.get("unified_diff") or data.get("patch") or ""
        if not patch_text.strip():
            raise AgentPatchError("LLM response did not include unified_diff")
        self._validate_patch(patch_text)
        self.git.apply_patch(repo_path, patch_text)
        return patch_text, data

    def _parse_json_response(self, content: str) -> dict:
        content = content.strip()
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\s*", "", content)
            content = re.sub(r"\s*```$", "", content)
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", content, flags=re.DOTALL)
            if match:
                return json.loads(match.group(0))
            raise AgentPatchError("LLM response is not valid JSON")

    def _validate_patch(self, patch_text: str) -> None:
        # 轻量校验：禁止绝对路径与父目录逃逸。git apply 本身也会拒绝很多非法 patch。
        for line in patch_text.splitlines():
            if line.startswith(("+++ ", "--- ", "diff --git ")):
                if "../" in line or line.startswith(("+++ /", "--- /")):
                    raise AgentPatchError("Patch contains unsafe path traversal or absolute path")
