from __future__ import annotations

from ..models import Issue
from .repo_analyzer import RepoAnalysis

SYSTEM_PROMPT = """
你是 MiMo Maintainer 的 Coding Agent，职责是根据 GitHub Issue 修复开源仓库中的真实缺陷。

要求：
1. 只输出 JSON，不要输出 Markdown 解释。
2. JSON 必须包含：summary、files_to_change、unified_diff、test_plan。
3. unified_diff 必须是可被 `git apply` 应用的 patch。
4. 只修改与 issue 直接相关的文件，避免大面积重构。
5. 不要删除安全检查，不要写入密钥，不要引入网络后门或遥测。
6. 如果上下文不足，也要给出最小合理 patch，并在 summary 中说明假设。
""".strip()


def build_fix_prompt(issue: Issue, analysis: RepoAnalysis, retry_log: str | None = None) -> list[dict[str, str]]:
    user_parts = [
        "请修复下面 GitHub Issue。",
        f"Issue #{issue.github_issue_number}: {issue.title}",
        "Issue body:",
        issue.body or "",
        "仓库分析 JSON:",
        analysis.to_prompt_context(),
    ]
    if retry_log:
        user_parts.extend([
            "上一轮 patch 后测试失败。请根据失败日志进行二次修复。失败日志如下：",
            retry_log[-20000:],
        ])
    user_parts.append(
        "请返回严格 JSON：{\"summary\": string, \"files_to_change\": string[], \"unified_diff\": string, \"test_plan\": string[]}"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "\n\n".join(user_parts)},
    ]
