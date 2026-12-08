from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from knowledge_assistant.constants import REFUSAL_MESSAGE


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_provider: Literal["ollama", "openai", "anthropic", "gemini"] = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "llama3.2"

    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-3.5-flash-lite"

    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    anthropic_api_key: str = ""
    anthropic_chat_model: str = "claude-3-5-haiku-latest"

    embedding_provider: Literal["fastembed", "openai"] = "fastembed"
    fastembed_model: str = "BAAI/bge-small-en-v1.5"

    handbook_chunk_level: Literal["section", "subsection"] = "section"
    data_dir: Path = Path("./data/sample_docs")
    index_dir: Path = Path("./data/index")
    audit_log_path: Path = Path("./logs/audit.jsonl")

    api_keys: str = Field(default="hr_key:hr,finance_key:finance,general_key:general")
    revoked_keys: str = Field(default="revoked_key")

    refusal_message: str = REFUSAL_MESSAGE

    retrieval_top_k: int = 12
    rerank_top_k: int = 6

    @field_validator("data_dir", "index_dir", "audit_log_path", mode="before")
    @classmethod
    def _expand_path(cls, v: object) -> object:
        if isinstance(v, str):
            return Path(v).expanduser()
        return v

    def parse_api_keys(self) -> dict[str, str]:
        mapping: dict[str, str] = {}
        for part in self.api_keys.split(","):
            part = part.strip()
            if not part or ":" not in part:
                continue
            key, team = part.split(":", 1)
            mapping[key.strip()] = team.strip()
        return mapping

    def parse_revoked_keys(self) -> set[str]:
        return {k.strip() for k in self.revoked_keys.split(",") if k.strip()}


def get_settings() -> Settings:
    return Settings()