from __future__ import annotations

import time
from dataclasses import dataclass

import httpx
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import LLMCallLog, MaintenanceTask
from ..security.secret_redactor import SecretRedactor


@dataclass
class LLMResponse:
    content: str
    prompt_tokens: int
    completion_tokens: int
    elapsed_ms: int
    model: str
    provider: str


class LLMClient:
    """OpenAI-compatible Chat Completions client.

    The default posture is OpenAI-first and provider-agnostic. Compatible
    gateways such as LiteLLM can still be used by changing environment values.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.redactor = SecretRedactor()

    def chat(
        self, messages: list[dict[str, str]], task_id: int | None = None, db: Session | None = None
    ) -> LLMResponse:
        if not self.settings.llm_api_base_url or not self.settings.llm_api_key:
            raise RuntimeError("LLM_API_BASE_URL and LLM_API_KEY are required before running the coding agent")

        url = self.settings.llm_api_base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self.settings.llm_model,
            "messages": messages,
            "temperature": self.settings.llm_temperature,
            "max_tokens": self.settings.llm_max_tokens,
        }
        headers = {"Authorization": f"Bearer {self.settings.llm_api_key}", "Content-Type": "application/json"}

        started = time.perf_counter()
        with httpx.Client(timeout=180) as client:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
        elapsed_ms = int((time.perf_counter() - started) * 1000)

        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        usage = data.get("usage") or {}
        result = LLMResponse(
            content=content,
            prompt_tokens=int(usage.get("prompt_tokens") or 0),
            completion_tokens=int(usage.get("completion_tokens") or 0),
            elapsed_ms=elapsed_ms,
            model=self.settings.llm_model,
            provider=self.settings.llm_provider,
        )
        if db is not None and task_id is not None:
            db.add(
                LLMCallLog(
                    task_id=task_id,
                    provider=result.provider,
                    model=result.model,
                    prompt_tokens=result.prompt_tokens,
                    completion_tokens=result.completion_tokens,
                    elapsed_ms=result.elapsed_ms,
                    request_preview=self.redactor.redact(str(messages), max_length=4000),
                    response_preview=self.redactor.redact(result.content, max_length=4000),
                )
            )
            task = db.get(MaintenanceTask, task_id)
            if task:
                task.prompt_tokens += result.prompt_tokens
                task.completion_tokens += result.completion_tokens
                task.elapsed_ms += result.elapsed_ms
            db.commit()
        return result
