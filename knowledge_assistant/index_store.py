from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from knowledge_assistant.config import get_settings
from knowledge_assistant.embeddings import get_embedder
from knowledge_assistant.ingest import SectionChunk, build_all_chunks


class KnowledgeIndex:
    def __init__(self, index_dir: Path) -> None:
        self.index_dir = index_dir
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self._vectors_path = index_dir / "vectors.npy"
        self._meta_path = index_dir / "chunks.json"
        self._catalog_path = index_dir / "catalog.json"
        self._vectors: np.ndarray | None = None
        self._chunks: list[dict[str, Any]] | None = None

    def _load(self) -> None:
        if self._vectors is not None:
            return
        if not self._vectors_path.exists() or not self._meta_path.exists():
            self._vectors = np.zeros((0, 1), dtype=np.float32)
            self._chunks = []
            return
        self._vectors = np.load(self._vectors_path)
        self._chunks = json.loads(self._meta_path.read_text(encoding="utf-8"))

    def count(self) -> int:
        self._load()
        return len(self._chunks or [])

    def rebuild(self, chunks: list[SectionChunk] | None = None) -> int:
        if self.index_dir.exists():
            for p in (self._vectors_path, self._meta_path, self._catalog_path):
                if p.exists():
                    p.unlink()
        self.index_dir.mkdir(parents=True, exist_ok=True)
        chunks = chunks or build_all_chunks()
        embedder = get_embedder()
        documents = [c.text for c in chunks]
        embeddings = np.array(embedder.embed_documents(documents), dtype=np.float32)
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True) + 1e-9
        embeddings = embeddings / norms

        meta: list[dict[str, Any]] = []
        for c in chunks:
            meta.append(
                {
                    "chunk_id": c.chunk_id,
                    "doc_id": c.doc_id,
                    "title": c.title,
                    "team": c.team,
                    "date": c.date,
                    "version": c.version,
                    "section_heading": c.section_heading,
                    "section_slug": c.section_slug,
                    "parent_section": c.parent_section or "",
                    "text": c.text,
                }
            )

        np.save(self._vectors_path, embeddings)
        self._meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")

        catalog = [
            {
                "doc_id": c.doc_id,
                "title": c.title,
                "team": c.team,
                "version": c.version,
            }
            for c in {ch.doc_id: ch for ch in chunks}.values()
        ]
        self._catalog_path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")

        self._vectors = embeddings
        self._chunks = meta
        return len(chunks)

    def query_embeddings(self, query_vector: list[float], *, n_results: int) -> dict[str, Any]:
        self._load()
        assert self._vectors is not None and self._chunks is not None
        if len(self._chunks) == 0:
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

        q = np.array(query_vector, dtype=np.float32)
        q = q / (np.linalg.norm(q) + 1e-9)
        sims = self._vectors @ q
        k = min(n_results, len(self._chunks))
        top_idx = np.argpartition(-sims, k - 1)[:k]
        top_idx = top_idx[np.argsort(-sims[top_idx])]

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict[str, Any]] = []
        distances: list[float] = []
        for i in top_idx:
            row = self._chunks[int(i)]
            ids.append(row["chunk_id"])
            documents.append(row["text"])
            metadatas.append({k: v for k, v in row.items() if k != "text"})
            distances.append(float(1.0 - sims[int(i)]))

        return {
            "ids": [ids],
            "documents": [documents],
            "metadatas": [metadatas],
            "distances": [distances],
        }


_index: KnowledgeIndex | None = None


def get_index() -> KnowledgeIndex:
    global _index
    if _index is None:
        _index = KnowledgeIndex(get_settings().index_dir)
    return _index