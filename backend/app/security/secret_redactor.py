from __future__ import annotations

import re


class SecretRedactor:
    """Redacts common credentials before text is stored or shown to maintainers."""

    _PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
        (re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"), "gh*_REDACTED"),
        (re.compile(r"sk-[A-Za-z0-9_-]{20,}"), "sk-REDACTED"),
        (re.compile(r"AKIA[0-9A-Z]{16}"), "AKIA_REDACTED"),
        (
            re.compile(
                r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
                re.DOTALL,
            ),
            "-----BEGIN PRIVATE KEY-----REDACTED-----END PRIVATE KEY-----",
        ),
        (
            re.compile(
                r"(?i)\b(api[_-]?key|token|secret|password)\b\s*[:=]\s*['\"]?[^'\"\s]{8,}",
            ),
            r"\1=REDACTED",
        ),
    )

    def redact(self, text: object, max_length: int | None = None) -> str:
        value = "" if text is None else str(text)
        for pattern, replacement in self._PATTERNS:
            value = pattern.sub(replacement, value)
        if max_length is not None:
            return value[:max_length]
        return value

    def contains_secret(self, text: object) -> bool:
        value = "" if text is None else str(text)
        return any(pattern.search(value) for pattern, _ in self._PATTERNS)
