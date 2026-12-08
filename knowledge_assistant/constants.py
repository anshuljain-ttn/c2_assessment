"""Shared messages — must stay identical for missing vs restricted."""

NOT_FOUND_MESSAGE = "Not found."
REFUSAL_MESSAGE = "I don't know"

# Teams that can see cross-team content
TEAM_VISIBILITY: dict[str, frozenset[str]] = {
    "hr": frozenset({"hr", "all"}),
    "finance": frozenset({"finance", "all"}),
    "general": frozenset({"all"}),
}