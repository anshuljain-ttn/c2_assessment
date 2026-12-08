import re
import time

from knowledge_assistant.constants import NOT_FOUND_MESSAGE, TEAM_VISIBILITY
from knowledge_assistant.ingest import DocumentMeta, SectionChunk

# Topics whose authoritative policy lives in another team's repository.
_TOPIC_RULES: tuple[tuple[str, frozenset[str]], ...] = (
    (r"salary\s*band|band\s+[a-e]\b|salary\s*range", frozenset({"hr"})),
    (r"annual\s+leave|carry\s*over|leave\s+days|sick\s+leave\s+days", frozenset({"hr"})),
    (r"disciplinary\s+(process|stage|hearing|investigation)", frozenset({"hr"})),
    (r"domestic\s+(travel|meal)|meal\s+allowance|business\s+class|financial\s+records|budget\s+approval|audit\s+checklist|vendor\s+quotes", frozenset({"finance"})),
)


def query_blocked_for_team(query: str, team: str) -> bool:
    q = query.lower()
    for pattern, owners in _TOPIC_RULES:
        if re.search(pattern, q) and team not in owners:
            return True
    return False


def allowed_teams(team: str) -> frozenset[str]:
    return TEAM_VISIBILITY.get(team, frozenset({"all"}))


def filter_chunks(chunks: list[SectionChunk], team: str) -> list[SectionChunk]:
    visible = allowed_teams(team)
    return [c for c in chunks if c.team in visible]


def filter_documents(docs: list[DocumentMeta], team: str) -> list[DocumentMeta]:
    visible = allowed_teams(team)
    return [d for d in docs if d.team in visible]


def generic_not_found_response() -> dict:
    """Same payload for missing IDs and permission denials (timing-normalized)."""
    time.sleep(0.02)
    return {"status": "not_found", "message": NOT_FOUND_MESSAGE}