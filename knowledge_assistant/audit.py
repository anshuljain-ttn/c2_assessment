import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from knowledge_assistant.config import get_settings


def _ensure_log_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def audit_log(
    *,
    team: str,
    tool: str,
    query: str,
    outcome: str,
    key_id: str = "",
    extra: dict[str, Any] | None = None,
) -> None:
    settings = get_settings()
    path = settings.audit_log_path
    _ensure_log_parent(path)
    entry: dict[str, Any] = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "team": team,
        "tool": tool,
        "query": query[:500],
        "outcome": outcome,
        "key_suffix": key_id,
    }
    if extra:
        entry["meta"] = {k: v for k, v in extra.items() if "key" not in k.lower()}
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")