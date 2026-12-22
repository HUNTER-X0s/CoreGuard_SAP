from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def isolated_test_storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure tests run against isolated SQLite & ChromaDB directories without mutating runtime state."""
    db_path = tmp_path / "test_audit.db"
    chroma_dir = tmp_path / "test_chroma"
    chroma_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("COREGUARD_AUDIT_DB_PATH", str(db_path))
    monkeypatch.setenv("COREGUARD_CHROMA_DIR", str(chroma_dir))

    from backend.app.config import get_settings
    from backend.app.engines.rag_store import get_rag_store

    get_settings.cache_clear()
    get_rag_store.cache_clear()
