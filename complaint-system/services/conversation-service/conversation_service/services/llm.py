"""Pluggable LLM for language detection and complaint-type classification.

Backends:
  - RuleLLM: keyword heuristics (no API key, deterministic — used for tests/offline).
  - GroqLLM: Llama 3.1 via Groq for smarter classification, with a rule fallback
    on any error so the conversation never breaks.
Selected by ConversationSettings.effective_llm_backend.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Protocol

from ..config import get_settings
from .catalog import get_types
from .language import detect_language

logger = logging.getLogger("cs.conversation.llm")


class LLM(Protocol):
    async def detect_language(self, text: str) -> str: ...

    async def classify(self, text: str, domain: str) -> str | None: ...


def _rule_classify(text: str, domain: str) -> str | None:
    low = text.lower()
    best_key, best_score = None, 0
    for ctype in get_types(domain):
        score = sum(1 for kw in ctype.keywords if kw in low)
        if score > best_score:
            best_key, best_score = ctype.key, score
    return best_key if best_score > 0 else None


class RuleLLM:
    async def detect_language(self, text: str) -> str:
        return detect_language(text)

    async def classify(self, text: str, domain: str) -> str | None:
        return _rule_classify(text, domain)


class GroqLLM:
    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model
        self._client = None

    @property
    def client(self):
        if self._client is None:
            from groq import AsyncGroq

            self._client = AsyncGroq(api_key=self.api_key)
        return self._client

    async def detect_language(self, text: str) -> str:
        # Cheap + reliable; no need to spend an API call on this.
        return detect_language(text)

    async def classify(self, text: str, domain: str) -> str | None:
        types = get_types(domain)
        if not types:
            return None
        valid = {t.key for t in types}
        catalogue = "\n".join(f"- {t.key}: {t.label_en}" for t in types)
        prompt = (
            "You classify a citizen's utility complaint into exactly one type key.\n"
            f"Allowed type keys for this organization:\n{catalogue}\n\n"
            f'Complaint: "{text}"\n\n'
            "Reply with ONLY the single best matching type key, or the word NONE."
        )
        try:
            resp = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                max_tokens=16,
            )
            answer = (resp.choices[0].message.content or "").strip().lower()
            for key in valid:
                if key in answer:
                    return key
            return None
        except Exception as exc:  # noqa: BLE001 - never break the chat on LLM errors
            logger.warning("groq_classify_failed error=%s; falling back to rules", exc)
            return _rule_classify(text, domain)


@lru_cache(maxsize=1)
def get_llm() -> LLM:
    settings = get_settings()
    if settings.effective_llm_backend == "groq" and settings.groq_api_key:
        logger.info("using GroqLLM model=%s", settings.groq_model)
        return GroqLLM(settings.groq_api_key, settings.groq_model)
    logger.info("using RuleLLM (no Groq key / rule backend)")
    return RuleLLM()
