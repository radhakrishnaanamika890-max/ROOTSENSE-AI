import json
import time
from typing import Any, Dict, Optional
import httpx
from pydantic import BaseModel

from app.core.config import settings


class AIResponse(BaseModel):
    provider_used: str
    model_used: str
    content: str
    structured_data: Optional[Dict[str, Any]] = None
    tokens_estimated: int = 0
    latency_ms: float = 0.0
    fallback_used: bool = False
    error: Optional[str] = None


class AIProviderClient:
    """
    Configurable AI reasoning client supporting:
    - deterministic (built-in rule-based & evidence-grounded reasoning)
    - ollama (local lightweight models)
    - gemini (Google Gemini REST API)
    - openai (OpenAI Chat Completions API)
    Always falls back cleanly to deterministic mode if an external LLM is unavailable.
    """

    def __init__(self, provider: Optional[str] = None):
        self.provider = (provider or settings.AI_PROVIDER).lower()
        self.timeout = settings.AI_TIMEOUT_SECONDS
        self.max_retries = settings.AI_MAX_RETRIES

    def reason(
        self,
        system_prompt: str,
        user_prompt: str,
        deterministic_fallback_fn,
        expect_json: bool = False,
    ) -> AIResponse:
        start = time.perf_counter()

        if self.provider == "deterministic":
            result = deterministic_fallback_fn()
            content = json.dumps(result) if isinstance(result, dict) else str(result)
            elapsed = (time.perf_counter() - start) * 1000
            return AIResponse(
                provider_used="deterministic",
                model_used="rootsense-deterministic-v1",
                content=content,
                structured_data=result if isinstance(result, dict) else None,
                tokens_estimated=max(32, len(user_prompt.split()) + len(content.split())),
                latency_ms=round(elapsed, 2),
                fallback_used=False,
            )

        last_error: Optional[str] = None
        for attempt in range(self.max_retries + 1):
            try:
                if self.provider == "ollama":
                    text, tokens = self._call_ollama(system_prompt, user_prompt, expect_json)
                    model_name = settings.OLLAMA_MODEL
                elif self.provider == "gemini" and settings.GEMINI_API_KEY:
                    text, tokens = self._call_gemini(system_prompt, user_prompt, expect_json)
                    model_name = settings.AI_MODEL
                elif self.provider == "openai" and settings.OPENAI_API_KEY:
                    text, tokens = self._call_openai(system_prompt, user_prompt, expect_json)
                    model_name = settings.AI_MODEL
                else:
                    raise ValueError(f"Provider '{self.provider}' not configured or missing API key")

                parsed = None
                if expect_json:
                    parsed = self._extract_json(text)

                elapsed = (time.perf_counter() - start) * 1000
                return AIResponse(
                    provider_used=self.provider,
                    model_used=model_name,
                    content=text,
                    structured_data=parsed,
                    tokens_estimated=tokens,
                    latency_ms=round(elapsed, 2),
                    fallback_used=False,
                )
            except Exception as exc:
                err_text = str(exc)
                for secret in (settings.GEMINI_API_KEY, settings.OPENAI_API_KEY):
                    if secret:
                        err_text = err_text.replace(secret, "[REDACTED]")
                last_error = err_text
                if attempt < self.max_retries:
                    time.sleep(0.25)

        # Deterministic fallback
        result = deterministic_fallback_fn()
        content = json.dumps(result) if isinstance(result, dict) else str(result)
        elapsed = (time.perf_counter() - start) * 1000
        return AIResponse(
            provider_used="deterministic",
            model_used="rootsense-deterministic-v1",
            content=content,
            structured_data=result if isinstance(result, dict) else None,
            tokens_estimated=max(32, len(user_prompt.split()) + len(content.split())),
            latency_ms=round(elapsed, 2),
            fallback_used=True,
            error=last_error,
        )

    def _call_ollama(self, system_prompt: str, user_prompt: str, expect_json: bool) -> tuple[str, int]:
        payload: Dict[str, Any] = {
            "model": settings.OLLAMA_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
        }
        if expect_json:
            payload["format"] = "json"
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{settings.OLLAMA_BASE_URL}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = data.get("message", {}).get("content", "")
            tokens = data.get("eval_count", 0) + data.get("prompt_eval_count", 0)
            return text, tokens or len(text.split())

    def _call_gemini(self, system_prompt: str, user_prompt: str, expect_json: bool) -> tuple[str, int]:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.AI_MODEL}:generateContent"
        )
        headers = {"x-goog-api-key": settings.GEMINI_API_KEY}
        payload: Dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"parts": [{"text": user_prompt}]}],
        }
        if expect_json:
            payload["generationConfig"] = {"responseMimeType": "application/json"}
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates", [])
            text = candidates[0]["content"]["parts"][0]["text"] if candidates else ""
            usage = data.get("usageMetadata", {})
            tokens = usage.get("totalTokenCount", len(text.split()))
            return text, tokens

    def _call_openai(self, system_prompt: str, user_prompt: str, expect_json: bool) -> tuple[str, int]:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
        payload: Dict[str, Any] = {
            "model": settings.AI_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
        }
        if expect_json:
            payload["response_format"] = {"type": "json_object"}
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            tokens = data.get("usage", {}).get("total_tokens", len(text.split()))
            return text, tokens

    @staticmethod
    def _extract_json(text: str) -> Optional[Dict[str, Any]]:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(text[start : end + 1])
                except json.JSONDecodeError:
                    return None
            return None


def get_ai_client(provider: Optional[str] = None) -> AIProviderClient:
    return AIProviderClient(provider=provider)
