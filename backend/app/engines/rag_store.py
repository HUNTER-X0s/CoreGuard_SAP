from __future__ import annotations

import hashlib
import math
import re
from functools import lru_cache
from typing import cast

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from backend.app.config import get_settings
from backend.app.engines.rag_knowledge_seed import SAP_KNOWLEDGE_DOCS
from backend.app.schemas import RagDocumentHit


class DeterministicSapEmbeddingFunction(EmbeddingFunction[Documents]):
    """Zero-network deterministic dense embedding function tuned for SAP tokens & n-grams."""

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    @staticmethod
    def name() -> str:
        return "coreguard_deterministic_sap_embedder"

    def get_config(self) -> dict[str, int]:
        return {"dim": self.dim}

    @classmethod
    def build_from_config(cls, config: dict[str, int]) -> DeterministicSapEmbeddingFunction:
        return cls(dim=int(config.get("dim", 256)))

    def __call__(self, input: Documents) -> Embeddings:
        vectors: list[list[float]] = []
        for doc in input:
            vec = [0.0] * self.dim
            tokens = re.findall(r"[A-Za-z0-9_/-]+", doc.lower())
            for tok in tokens:
                idx = int(hashlib.blake2b(tok.encode("utf-8"), digest_size=4).hexdigest(), 16) % self.dim
                weight = 2.4 if tok.upper() in {"KONV", "BSEG", "VBUK", "MSEG", "MKPF", "ACDOCA", "MATDOC", "PRCD_ELEMENTS", "ENQHISOVR", "TSV_TNEW_PAGE_ALLOC_FAILED", "SM21", "ST22", "R68"} else 1.0
                vec[idx] += weight
                if len(tok) >= 4:
                    for i in range(len(tok) - 2):
                        ng = tok[i : i + 3]
                        ng_idx = int(hashlib.blake2b(ng.encode("utf-8"), digest_size=4).hexdigest(), 16) % self.dim
                        vec[ng_idx] += 0.35
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vectors.append([round(v / norm, 6) for v in vec])
        return cast(Embeddings, vectors)


class SapRagStore:
    def __init__(self, persist_dir: str) -> None:
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.embedder = DeterministicSapEmbeddingFunction(dim=256)
        self.collection = self.client.get_or_create_collection(
            name="coreguard_sap_knowledge",
            embedding_function=self.embedder,
            metadata={"hnsw:space": "cosine"},
        )
        self._ensure_seeded()

    def _ensure_seeded(self) -> None:
        existing = self.collection.count()
        if existing >= len(SAP_KNOWLEDGE_DOCS):
            return
        ids = [d["id"] for d in SAP_KNOWLEDGE_DOCS]
        docs = [f"{d['title']}\n{d['content']}\nTarget API: {d['target_api']}\nSAP Note: {d['sap_note']}" for d in SAP_KNOWLEDGE_DOCS]
        metas = [
            {
                "title": d["title"],
                "category": d["category"],
                "sap_note": d["sap_note"],
                "clean_core_level": d["clean_core_level"],
                "target_api": d["target_api"],
            }
            for d in SAP_KNOWLEDGE_DOCS
        ]
        self.collection.upsert(ids=ids, documents=docs, metadatas=metas)

    def count(self) -> int:
        return int(self.collection.count())

    def search(self, query: str, top_k: int = 4) -> list[RagDocumentHit]:
        safe_k = max(1, min(top_k, len(SAP_KNOWLEDGE_DOCS)))
        res = self.collection.query(query_texts=[query], n_results=safe_k)
        ids = (res.get("ids") or [[]])[0]
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        distances = (res.get("distances") or [[]])[0]

        hits: list[RagDocumentHit] = []
        for idx, doc_id in enumerate(ids):
            meta = metas[idx] or {}
            dist = float(distances[idx]) if idx < len(distances) else 0.5
            similarity = round(max(0.0, min(1.0, 1.0 - dist)), 4)
            text = docs[idx] if idx < len(docs) else ""
            hits.append(
                RagDocumentHit(
                    doc_id=str(doc_id),
                    title=str(meta.get("title", doc_id)),
                    category=str(meta.get("category", "SAP Clean Core")),
                    sap_note=str(meta.get("sap_note", "N/A")),
                    clean_core_level=str(meta.get("clean_core_level", "Level A")),
                    target_api=str(meta.get("target_api", "")),
                    snippet=text[:360],
                    similarity_score=similarity,
                )
            )
        return hits


@lru_cache(maxsize=1)
def get_rag_store() -> SapRagStore:
    settings = get_settings()
    return SapRagStore(str(settings.chroma_persist_dir))
