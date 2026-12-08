from __future__ import annotations

import re
from dataclasses import dataclass

from knowledge_assistant.access import allowed_teams, filter_documents, query_blocked_for_team
from knowledge_assistant.config import get_settings
from knowledge_assistant.embeddings import get_embedder
from knowledge_assistant.index_store import get_index
from knowledge_assistant.ingest import DocumentMeta, SectionChunk, build_all_chunks, list_document_catalog


@dataclass
class RetrievedChunk:
    chunk_id: str
    doc_id: str
    title: str
    team: str
    section_heading: str
    section_slug: str
    parent_section: str | None
    text: str
    score: float


def _lexical_score(query: str, text: str) -> float:
    q_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))
    if not q_tokens:
        return 0.0
    t_tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
    return len(q_tokens & t_tokens) / len(q_tokens)


def rerank(query: str, candidates: list[RetrievedChunk]) -> list[RetrievedChunk]:
    rescored: list[RetrievedChunk] = []
    for c in candidates:
        distance = c.score
        lex = _lexical_score(query, c.text + " " + c.section_heading)
        combined = 0.7 * (1.0 / (1.0 + distance)) + 0.3 * lex
        rescored.append(
            RetrievedChunk(
                chunk_id=c.chunk_id,
                doc_id=c.doc_id,
                title=c.title,
                team=c.team,
                section_heading=c.section_heading,
                section_slug=c.section_slug,
                parent_section=c.parent_section,
                text=c.text,
                score=combined,
            )
        )
    rescored.sort(key=lambda x: x.score, reverse=True)
    settings = get_settings()
    return rescored[: settings.rerank_top_k]


def search_knowledge(query: str, team: str) -> list[RetrievedChunk]:
    if query_blocked_for_team(query, team):
        return []
    settings = get_settings()
    embedder = get_embedder()
    index = get_index()
    raw = index.query_embeddings(embedder.embed_query(query), n_results=settings.retrieval_top_k * 3)
    visible = allowed_teams(team)
    candidates: list[RetrievedChunk] = []
    ids = raw.get("ids", [[]])[0]
    docs = raw.get("documents", [[]])[0]
    metas = raw.get("metadatas", [[]])[0]
    dists = raw.get("distances", [[]])[0]
    for chunk_id, doc, meta, dist in zip(ids, docs, metas, dists):
        if meta.get("team") not in visible:
            continue
        candidates.append(
            RetrievedChunk(
                chunk_id=chunk_id,
                doc_id=meta["doc_id"],
                title=meta["title"],
                team=meta["team"],
                section_heading=meta["section_heading"],
                section_slug=meta["section_slug"],
                parent_section=meta.get("parent_section") or None,
                text=doc,
                score=float(dist),
            )
        )
        if len(candidates) >= settings.retrieval_top_k * 2:
            break
    return rerank(query, candidates)


_chunks_cache: list[SectionChunk] | None = None


def all_chunks() -> list[SectionChunk]:
    global _chunks_cache
    if _chunks_cache is None:
        _chunks_cache = build_all_chunks()
    return _chunks_cache


def get_section(doc_id: str, section_slug: str, team: str) -> SectionChunk | None:
    visible = allowed_teams(team)
    slug = section_slug.strip().lower()
    for ch in all_chunks():
        if ch.doc_id != doc_id:
            continue
        if ch.team not in visible:
            return None
        if ch.section_slug == slug:
            return ch
    return None


def list_sources(team: str) -> list[DocumentMeta]:
    return filter_documents(list_document_catalog(), team)