import re
import unicodedata


def slugify_heading(text: str) -> str:
    """Turn 'Band Structure' or '5. Remote and Hybrid Working' into URL slugs."""
    t = text.strip()
    t = re.sub(r"^\d+\.?\s*", "", t)
    t = unicodedata.normalize("NFKD", t)
    t = t.encode("ascii", "ignore").decode("ascii")
    t = t.lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t or "section"