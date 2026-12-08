#!/usr/bin/env python3
"""Build or rebuild the vector index from sample_docs."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from knowledge_assistant.config import get_settings
from knowledge_assistant.index_store import get_index
from knowledge_assistant.ingest import build_all_chunks


def main() -> None:
    settings = get_settings()
    chunks = build_all_chunks(settings.data_dir)
    count = get_index().rebuild(chunks)
    print(f"Indexed {count} sections from {settings.data_dir} (handbook_level={settings.handbook_chunk_level})")


if __name__ == "__main__":
    main()