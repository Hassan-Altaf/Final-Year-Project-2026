"""Conversation Service settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from cs_common.config import BaseServiceSettings, find_repo_root, load_settings
from cs_common.constants import SERVICES

SERVICE_NAME = "conversation-service"
SERVICE_DIR = Path(__file__).resolve().parents[1]


class ConversationSettings(BaseServiceSettings):
    # LLM backend: "auto" (groq if GROQ_API_KEY set, else rule), "groq" or "rule".
    conversation_llm_backend: str = "auto"
    groq_model: str = "llama-3.1-8b-instant"
    # How many RAG matches to consider.
    rag_top_k: int = 3
    # Minimum top-match similarity to accept a RAG classification.
    rag_match_threshold: float = 0.25
    # Emergency-only escape hatch. The knowledge base (RAG) is the single source of
    # truth for complaint types/fields. When True, and ONLY when RAG is unreachable
    # or returns no match, the engine falls back to the built-in catalog. Default OFF
    # so the system never silently serves stale hardcoded data (FR-07 / FR-28).
    enable_catalog_fallback: bool = False

    # Voice (Groq Whisper) + photo verification (Groq vision). Need GROQ_API_KEY.
    groq_whisper_model: str = "whisper-large-v3"
    groq_vision_model: str = "meta-llama/llama-4-scout-17b-16e-instruct"
    max_audio_mb: int = 25
    max_photo_mb: int = 5
    photo_dir_override: str = ""

    @property
    def effective_llm_backend(self) -> str:
        if self.conversation_llm_backend != "auto":
            return self.conversation_llm_backend
        return "groq" if self.groq_api_key else "rule"

    @property
    def voice_enabled(self) -> bool:
        return bool(self.groq_api_key)

    @property
    def photo_dir(self) -> Path:
        if self.photo_dir_override:
            return Path(self.photo_dir_override)
        return find_repo_root(SERVICE_DIR) / "data" / "photos"


@lru_cache
def get_settings() -> ConversationSettings:
    return load_settings(SERVICE_NAME, SERVICE_DIR, SERVICES[SERVICE_NAME].port, ConversationSettings)
