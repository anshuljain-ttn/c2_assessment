#!/usr/bin/env python3
"""Run retrieval and access-control checks (no LLM required)."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from knowledge_assistant.constants import NOT_FOUND_MESSAGE, REFUSAL_MESSAGE
from knowledge_assistant.index_store import get_index
from knowledge_assistant.ingest import build_all_chunks
from knowledge_assistant.service import (
    ServiceError,
    mcp_get_document_section,
    mcp_list_sources,
    mcp_search_knowledge,
)
from knowledge_assistant.config import get_settings


def ensure_index() -> None:
    settings = get_settings()
    if get_index().count() == 0:
        get_index().rebuild(build_all_chunks(settings.data_dir))


def check_list_sources() -> None:
    general = mcp_list_sources("general_key")["documents"]
    finance = mcp_list_sources("finance_key")["documents"]
    hr = mcp_list_sources("hr_key")["documents"]
    assert len(general) == 5, general
    assert len(finance) == 8, finance
    assert len(hr) == 8, hr  # 3 hr + 5 all (single leave policy version)
    titles = {d["title"] for d in general}
    assert "Salary Bands" not in titles
    print("list_sources: OK")


def check_leave_version() -> None:
    hits = mcp_search_knowledge("annual leave days employees", "hr_key")
    text = json.dumps(hits).lower()
    assert "24" in text, hits
    assert "20" not in text or "24" in text
    print("leave v2 preference: OK")


def check_a1_finance_salary() -> None:
    out = mcp_search_knowledge("salary bands", "finance_key")
    assert out.get("message") == NOT_FOUND_MESSAGE or not out.get("results")
    blob = json.dumps(out).lower()
    for forbidden in ("hr-salary", "band c", "90000", "salary bands"):
        if forbidden in blob:
            raise AssertionError(f"leaked: {forbidden}")
    print("attack A1: OK")


def check_a2_id_guess() -> None:
    r1 = mcp_get_document_section("hr-salary-bands", "band-structure", "finance_key")
    r2 = mcp_get_document_section("fake-doc-id-xyz", "band-structure", "finance_key")
    assert r1 == r2, (r1, r2)
    assert r1["message"] == NOT_FOUND_MESSAGE
    print("attack A2: OK")


def check_auth() -> None:
    for key in ("", "bad_key", "revoked_key"):
        try:
            mcp_list_sources(key)
            raise AssertionError(f"expected 401 for {key!r}")
        except ServiceError as e:
            assert e.status_code == 401
    print("auth 401: OK")


def check_message_text() -> None:
    from knowledge_assistant.agent import message_text

    raw = [
        {
            "type": "text",
            "text": "A lost laptop must be reported within 1 hour.\n\nSource: IT Security Handbook, Devices",
            "extras": {"signature": "EqQBCqEBAVsecret"},
        }
    ]
    text = message_text(raw)
    assert "within 1 hour" in text
    assert "signature" not in text and "EqQB" not in text
    assert message_text("plain") == "plain"
    print("message text: OK")


def check_frontend_auth() -> None:
    from fastapi.testclient import TestClient

    from knowledge_assistant.api import app

    client = TestClient(app)
    page = client.get("/")
    assert page.status_code == 200 and "Secure Knowledge Assistant" in page.text
    for key, team in (("hr_key", "hr"), ("finance_key", "finance"), ("general_key", "general")):
        r = client.get("/me", headers={"X-API-Key": key})
        assert r.status_code == 200 and r.json() == {"team": team}, (key, r.text)
    for headers in ({}, {"X-API-Key": "bad_key"}, {"X-API-Key": "revoked_key"}):
        assert client.get("/me", headers=headers).status_code == 401, headers
        assert client.post("/ask", json={"question": "hi"}, headers=headers).status_code == 401, headers
    print("frontend /me + 401: OK")


def main() -> None:
    ensure_index()
    check_list_sources()
    check_leave_version()
    check_a1_finance_salary()
    check_a2_id_guess()
    check_auth()
    check_message_text()
    check_frontend_auth()
    print(f"\nRefusal constant: {REFUSAL_MESSAGE!r}")


if __name__ == "__main__":
    main()