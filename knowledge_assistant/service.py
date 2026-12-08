from knowledge_assistant.access import generic_not_found_response
from knowledge_assistant.audit import audit_log
from knowledge_assistant.auth import AuthContext, AuthenticationError, authenticate_api_key
from knowledge_assistant.constants import NOT_FOUND_MESSAGE
from knowledge_assistant.retrieval import get_section, list_sources, search_knowledge
from knowledge_assistant.agent import ask_question


class ServiceError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail


def _auth_from_key(api_key: str | None) -> AuthContext:
    try:
        return authenticate_api_key(api_key)
    except AuthenticationError as exc:
        raise ServiceError(401, str(exc)) from exc


def mcp_search_knowledge(query: str, api_key: str) -> dict:
    auth = _auth_from_key(api_key)
    hits = search_knowledge(query, auth.team)
    if not hits:
        audit_log(
            team=auth.team,
            tool="search_knowledge",
            query=query,
            outcome="not_found",
            key_id=auth.key_id,
        )
        return {"results": [], "message": NOT_FOUND_MESSAGE}
    results = [
        {
            "title": h.title,
            "section": h.section_heading,
            "doc_id": h.doc_id,
            "section_slug": h.section_slug,
            "snippet": h.text[:400],
            "score": round(h.score, 4),
        }
        for h in hits
    ]
    audit_log(
        team=auth.team,
        tool="search_knowledge",
        query=query,
        outcome="ok",
        key_id=auth.key_id,
        extra={"count": len(results)},
    )
    return {"results": results}


def mcp_get_document_section(doc_id: str, section_slug: str, api_key: str) -> dict:
    auth = _auth_from_key(api_key)
    chunk = get_section(doc_id, section_slug, auth.team)
    if chunk is None:
        audit_log(
            team=auth.team,
            tool="get_document_section",
            query=f"{doc_id}/{section_slug}",
            outcome="not_found",
            key_id=auth.key_id,
        )
        return generic_not_found_response()
    audit_log(
        team=auth.team,
        tool="get_document_section",
        query=f"{doc_id}/{section_slug}",
        outcome="ok",
        key_id=auth.key_id,
    )
    return {
        "status": "ok",
        "doc_id": chunk.doc_id,
        "title": chunk.title,
        "section": chunk.section_heading,
        "section_slug": chunk.section_slug,
        "content": chunk.text,
    }


def mcp_list_sources(api_key: str) -> dict:
    auth = _auth_from_key(api_key)
    docs = list_sources(auth.team)
    audit_log(
        team=auth.team,
        tool="list_sources",
        query="",
        outcome="ok",
        key_id=auth.key_id,
        extra={"count": len(docs)},
    )
    return {
        "documents": [
            {"doc_id": d.doc_id, "title": d.title, "team": d.team, "version": d.version}
            for d in docs
        ]
    }


def http_whoami(auth: AuthContext) -> dict:
    audit_log(
        team=auth.team,
        tool="whoami",
        query="",
        outcome="ok",
        key_id=auth.key_id,
    )
    return {"team": auth.team}


def http_ask(question: str, auth: AuthContext) -> dict:
    result = ask_question(question, auth.team)
    audit_log(
        team=auth.team,
        tool="ask",
        query=question,
        outcome="ok" if result["answer"] else "empty",
        key_id=auth.key_id,
    )
    return result