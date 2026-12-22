from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Typed configuration for CoreGuard SAP backend, MCP server, ML, and RAG."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CoreGuard SAP"
    app_version: str = "1.0.0"
    coreguard_host: str = "127.0.0.1"
    coreguard_backend_port: int = 8002
    coreguard_frontend_url: str = "http://localhost:3002"
    coreguard_confidence_threshold: float = 0.75
    max_input_chars: int = 100_000

    # Optional Cloud/Local LLM settings
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3:latest"
    ollama_enabled: bool = False

    # Storage & Artifacts
    ml_artifacts_dir: Path = ROOT_DIR / "ml" / "artifacts"
    ml_data_dir: Path = ROOT_DIR / "ml" / "data"
    backend_data_dir: Path = ROOT_DIR / "backend" / "data"
    chroma_persist_dir: Path = ROOT_DIR / "backend" / "data" / "chroma"
    audit_db_path: Path = ROOT_DIR / "backend" / "data" / "coreguard_audit.db"
    log_file_path: Path = ROOT_DIR / "backend" / "logs" / "coreguard.jsonl"
    mcp_server_script: Path = ROOT_DIR / "mcp_server" / "server.py"

    def ensure_directories(self) -> None:
        self.ml_artifacts_dir.mkdir(parents=True, exist_ok=True)
        self.ml_data_dir.mkdir(parents=True, exist_ok=True)
        self.backend_data_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        self.log_file_path.parent.mkdir(parents=True, exist_ok=True)

    def active_llm_provider_label(self) -> str:
        if self.groq_api_key.strip():
            return "External Cloud Analysis"
        if self.gemini_api_key.strip():
            return "External Cloud Analysis"
        if self.ollama_enabled:
            return "Local Policy Analysis"
        return "Standard Rule Verification"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    # Allow runtime override from environment variables in tests
    if os.getenv("COREGUARD_AUDIT_DB_PATH"):
        settings.audit_db_path = Path(os.environ["COREGUARD_AUDIT_DB_PATH"])
    if os.getenv("COREGUARD_CHROMA_DIR"):
        settings.chroma_persist_dir = Path(os.environ["COREGUARD_CHROMA_DIR"])
    settings.ensure_directories()
    return settings
