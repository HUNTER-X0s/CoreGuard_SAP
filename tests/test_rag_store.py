from __future__ import annotations

from backend.app.engines.rag_store import get_rag_store


def test_chromadb_seeded_and_retrieves_konv_note() -> None:
    store = get_rag_store()
    assert store.count() >= 9
    hits = store.search("KONV pricing condition PRCD_ELEMENTS SAP Note 2220005", top_k=3)
    assert len(hits) == 3
    notes = [h.sap_note for h in hits]
    assert "2220005" in notes


def test_chromadb_retrieves_basis_enqhisovr_runbook() -> None:
    store = get_rag_store()
    hits = store.search("ENQHISOVR SM12 lock table overflow R68 rollback", top_k=3)
    assert any(h.sap_note == "2917868" for h in hits)
