from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

TEXT_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".rb",
    ".php",
    ".cs",
    ".cpp",
    ".c",
    ".h",
    ".hpp",
    ".md",
    ".toml",
    ".yaml",
    ".yml",
    ".json",
    ".ini",
    ".cfg",
    ".txt",
    ".sh",
    ".sql",
    ".html",
    ".css",
}

IGNORE_DIRS = {
    ".git",
    "node_modules",
    ".next",
    "dist",
    "build",
    "target",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".cache",
}


@dataclass
class RepoAnalysis:
    root: str
    readme: str | None
    dependency_files: list[str]
    package_manager: str | None
    language_hints: list[str]
    install_commands: list[str]
    test_commands: list[str]
    lint_commands: list[str]
    build_commands: list[str]
    tree: str
    context_files: dict[str, str]

    def to_dict(self) -> dict:
        return asdict(self)

    def to_prompt_context(self) -> str:
        payload = self.to_dict()
        # 避免 prompt 过大，context_files 已在外层限制长度。
        return json.dumps(payload, ensure_ascii=False, indent=2)


class RepoAnalyzer:
    def analyze(self, repo_path: Path, issue_text: str = "") -> RepoAnalysis:
        dependency_files = self._find_dependency_files(repo_path)
        language_hints = self._detect_languages(repo_path, dependency_files)
        package_manager = self._detect_package_manager(repo_path)
        install, tests, lint, build = self._infer_commands(repo_path, package_manager)
        tree = self._build_tree(repo_path)
        readme = self._read_first_existing(repo_path, ["README.md", "README.rst", "README.txt"])
        context_files = self._select_context_files(repo_path, issue_text)

        return RepoAnalysis(
            root=str(repo_path),
            readme=readme,
            dependency_files=dependency_files,
            package_manager=package_manager,
            language_hints=language_hints,
            install_commands=install,
            test_commands=tests,
            lint_commands=lint,
            build_commands=build,
            tree=tree,
            context_files=context_files,
        )

    def _find_dependency_files(self, repo_path: Path) -> list[str]:
        names = [
            "package.json",
            "pnpm-lock.yaml",
            "yarn.lock",
            "package-lock.json",
            "pyproject.toml",
            "requirements.txt",
            "setup.py",
            "setup.cfg",
            "pytest.ini",
            "go.mod",
            "Cargo.toml",
            "pom.xml",
            "build.gradle",
            "Gemfile",
        ]
        return [name for name in names if (repo_path / name).exists()]

    def _detect_languages(self, repo_path: Path, dependency_files: list[str]) -> list[str]:
        hints: set[str] = set()
        if any(f in dependency_files for f in ["pyproject.toml", "requirements.txt", "setup.py"]):
            hints.add("python")
        if "package.json" in dependency_files:
            hints.add("node")
        if "go.mod" in dependency_files:
            hints.add("go")
        if "Cargo.toml" in dependency_files:
            hints.add("rust")

        ext_map = {
            ".py": "python",
            ".ts": "typescript",
            ".tsx": "typescript",
            ".js": "javascript",
            ".go": "go",
            ".rs": "rust",
        }
        for path in repo_path.rglob("*"):
            if path.is_dir() or any(part in IGNORE_DIRS for part in path.parts):
                continue
            if path.suffix in ext_map:
                hints.add(ext_map[path.suffix])
        return sorted(hints)

    def _detect_package_manager(self, repo_path: Path) -> str | None:
        if (repo_path / "pnpm-lock.yaml").exists():
            return "pnpm"
        if (repo_path / "yarn.lock").exists():
            return "yarn"
        if (repo_path / "package-lock.json").exists():
            return "npm"
        if (repo_path / "package.json").exists():
            return "npm"
        if (repo_path / "poetry.lock").exists():
            return "poetry"
        if (repo_path / "pyproject.toml").exists():
            return "pip"
        if (repo_path / "requirements.txt").exists():
            return "pip"
        return None

    def _infer_commands(
        self, repo_path: Path, package_manager: str | None
    ) -> tuple[list[str], list[str], list[str], list[str]]:
        install: list[str] = []
        tests: list[str] = []
        lint: list[str] = []
        build: list[str] = []

        package_json = repo_path / "package.json"
        if package_json.exists():
            data = json.loads(package_json.read_text(encoding="utf-8"))
            scripts = data.get("scripts", {})
            if package_manager == "pnpm":
                install.append("corepack enable && pnpm install --frozen-lockfile || pnpm install")
                run = "pnpm"
            elif package_manager == "yarn":
                install.append("corepack enable && yarn install --frozen-lockfile || yarn install")
                run = "yarn"
            else:
                install.append("npm ci || npm install")
                run = "npm run"
            if "test" in scripts:
                tests.append(f"{run} test")
            if "lint" in scripts:
                lint.append(f"{run} lint")
            if "build" in scripts:
                build.append(f"{run} build")

        if (repo_path / "requirements.txt").exists():
            install.append("python -m pip install -U pip && pip install -r requirements.txt")
        if (repo_path / "pyproject.toml").exists() and not (repo_path / "requirements.txt").exists():
            install.append("python -m pip install -U pip && pip install -e '.[test]' || pip install -e .")
        if any((repo_path / name).exists() for name in ["pytest.ini", "pyproject.toml", "setup.cfg"]) or list(
            repo_path.glob("tests/test_*.py")
        ):
            tests.append("pytest -q")
        if (repo_path / "go.mod").exists():
            tests.append("go test ./...")
        if (repo_path / "Cargo.toml").exists():
            tests.append("cargo test")
        return self._dedupe(install), self._dedupe(tests), self._dedupe(lint), self._dedupe(build)

    def _build_tree(self, repo_path: Path, limit: int = 220) -> str:
        lines: list[str] = []
        count = 0
        for path in sorted(repo_path.rglob("*")):
            if count >= limit:
                lines.append("...")
                break
            rel = path.relative_to(repo_path)
            if any(part in IGNORE_DIRS for part in rel.parts):
                continue
            depth = len(rel.parts) - 1
            prefix = "  " * depth + ("- " if path.is_file() else "+ ")
            lines.append(prefix + rel.name)
            count += 1
        return "\n".join(lines)

    def _read_first_existing(self, repo_path: Path, names: list[str], max_chars: int = 20000) -> str | None:
        for name in names:
            path = repo_path / name
            if path.exists():
                return path.read_text(encoding="utf-8", errors="ignore")[:max_chars]
        return None

    def _select_context_files(
        self, repo_path: Path, issue_text: str, max_files: int = 16, max_chars_each: int = 12000
    ) -> dict[str, str]:
        keywords = self._keywords(issue_text)
        candidates: list[tuple[int, Path]] = []
        for path in repo_path.rglob("*"):
            if path.is_dir():
                continue
            rel = path.relative_to(repo_path)
            if any(part in IGNORE_DIRS for part in rel.parts):
                continue
            if path.suffix.lower() not in TEXT_EXTENSIONS:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            score = 0
            lower = text.lower()
            rel_lower = str(rel).lower()
            for kw in keywords:
                if kw in rel_lower:
                    score += 8
                score += min(lower.count(kw), 5)
            if path.name.lower() in {"readme.md", "package.json", "pyproject.toml", "requirements.txt"}:
                score += 4
            if score > 0:
                candidates.append((score, path))
        candidates.sort(key=lambda item: item[0], reverse=True)
        result: dict[str, str] = {}
        for _, path in candidates[:max_files]:
            rel = str(path.relative_to(repo_path))
            result[rel] = path.read_text(encoding="utf-8", errors="ignore")[:max_chars_each]
        return result

    def _keywords(self, text: str) -> list[str]:
        words = re.findall(r"[a-zA-Z0-9_\-]{3,}", text.lower())
        stop = {"the", "and", "that", "this", "with", "from", "when", "issue", "error", "failed", "please"}
        return [w for w in dict.fromkeys(words) if w not in stop][:40]

    def _dedupe(self, values: list[str]) -> list[str]:
        return list(dict.fromkeys(v for v in values if v))
