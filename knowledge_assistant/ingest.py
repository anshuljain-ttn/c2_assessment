from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import frontmatter

from knowledge_assistant.config import get_settings
from knowledge_assistant.text_utils import slugify_heading


@dataclass(frozen=True)
class DocumentMeta:
    title: str
    doc_id: str
    team: str
    date: str
    version: str
    status: str
    source_path: str


@dataclass(frozen=True)
class SectionChunk:
    chunk_id: str
    doc_id: str
    title: str
    team: str
    date: str
    version: str
    section_heading: str
    section_slug: str
    parent_section: str | None
    text: str
    source_path: str


def _parse_version_key(version: str, date: str) -> tuple:
    try:
        parts = [float(p) for p in re.findall(r"\d+\.?\d*", version)]
        ver = parts[0] if parts else 0.0
    except ValueError:
        ver = 0.0
    return (ver, date)


def load_markdown_documents(data_dir: Path) -> list[tuple[DocumentMeta, str]]:
    by_doc_id: dict[str, list[tuple[DocumentMeta, str]]] = {}
    for path in sorted(data_dir.glob("*.md")):
        post = frontmatter.load(path)
        meta = post.metadata
        doc = DocumentMeta(
            title=str(meta.get("title", path.stem)),
            doc_id=str(meta["doc_id"]),
            team=str(meta["team"]),
            date=str(meta.get("date", "")),
            version=str(meta.get("version", "0")),
            status=str(meta.get("status", "")),
            source_path=str(path),
        )
        by_doc_id.setdefault(doc.doc_id, []).append((doc, post.content))

    latest: list[tuple[DocumentMeta, str]] = []
    for _doc_id, items in by_doc_id.items():
        items.sort(key=lambda x: _parse_version_key(x[0].version, x[0].date), reverse=True)
        latest.append(items[0])
    return latest


def _split_sections(body: str, heading_pattern: str) -> list[tuple[str, str]]:
    pattern = re.compile(rf"^{heading_pattern}\s+(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(body))
    if not matches:
        return [("Document", body.strip())]
    sections: list[tuple[str, str]] = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        heading = m.group(1).strip()
        content = body[start:end].strip()
        sections.append((heading, content))
    return sections


def chunk_document(
    doc: DocumentMeta,
    body: str,
    handbook_chunk_level: str,
) -> list[SectionChunk]:
    chunks: list[SectionChunk] = []
    is_handbook = doc.doc_id == "all-employee-handbook"

    if is_handbook and handbook_chunk_level == "subsection":
        level2 = _split_sections(body, r"##")
        for parent_heading, parent_block in level2:
            parent_slug = slugify_heading(parent_heading)
            subs = _split_sections(parent_block, r"###")
            if len(subs) == 1 and subs[0][0] == "Document":
                heading = parent_heading
                text = parent_block
                slug = parent_slug
                chunks.append(
                    _make_chunk(doc, heading, slug, None, text),
                )
                continue
            for sub_heading, sub_text in subs:
                if sub_heading == "Document":
                    continue
                slug = slugify_heading(sub_heading)
                chunks.append(
                    _make_chunk(doc, sub_heading, slug, parent_heading, sub_text),
                )
    else:
        for heading, text in _split_sections(body, r"##"):
            slug = slugify_heading(heading)
            chunks.append(_make_chunk(doc, heading, slug, None, text))

    return chunks


def _make_chunk(
    doc: DocumentMeta,
    heading: str,
    slug: str,
    parent: str | None,
    text: str,
) -> SectionChunk:
    chunk_id = f"{doc.doc_id}::{slug}"
    return SectionChunk(
        chunk_id=chunk_id,
        doc_id=doc.doc_id,
        title=doc.title,
        team=doc.team,
        date=doc.date,
        version=doc.version,
        section_heading=heading,
        section_slug=slug,
        parent_section=parent,
        text=text,
        source_path=doc.source_path,
    )


def build_all_chunks(data_dir: Path | None = None) -> list[SectionChunk]:
    settings = get_settings()
    root = data_dir or settings.data_dir
    handbook_level = settings.handbook_chunk_level
    all_chunks: list[SectionChunk] = []
    for doc, body in load_markdown_documents(root):
        all_chunks.extend(chunk_document(doc, body, handbook_level))
    return all_chunks


def list_document_catalog(data_dir: Path | None = None) -> list[DocumentMeta]:
    docs: list[DocumentMeta] = []
    for doc, _ in load_markdown_documents(data_dir or get_settings().data_dir):
        docs.append(doc)
    return sorted(docs, key=lambda d: d.doc_id)