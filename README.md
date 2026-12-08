# Secure Knowledge Assistant

RAG assistant over company policy documents with **server-side** team access control, MCP tools, and a LangGraph Q&A agent. Built for the C2 assessment dataset (12 markdown policies).

## Features

- Section-based chunking with `team`, `date`, and `version` metadata (only the latest version per `doc_id` is indexed)
- FastEmbed vector search + lightweight lexical reranking
- API keys map to teams: `hr_key`, `finance_key`, `general_key` (+ `revoked_key` for tests)
- MCP: `search_knowledge`, `get_document_section`, `list_sources`
- HTTP: `POST /ask` with `Authorization: Bearer <key>` or `X-API-Key`
- Web UI at `/`: pick a role, enter that role's API key, then ask questions (the server still decides access from the key)
- LangGraph agent: retrieve → optional one-shot query rewrite → answer with citation or uniform refusal
- LLM: **Gemini** (free-tier key) via `LLM_PROVIDER=gemini`; Ollama, OpenAI and Anthropic are also supported
- Audit log (`logs/audit.jsonl`): timestamp, team, tool, query, outcome — no raw keys or restricted bodies

See [docs/architecture.md](docs/architecture.md) for diagrams.

## Quick start (local)

**Requires Python 3.10+** (3.12 recommended; the MCP SDK does not publish wheels for 3.9). Check with `python3 --version`.

```bash
cd ~/Projects/secure-knowledge-assistant
python3.12 -m venv .venv   # required: MCP needs 3.10+; avoid Apple `python3` (3.9) for the venv
source .venv/bin/activate
python --version          # must show 3.10+
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set GEMINI_API_KEY (free key: https://aistudio.google.com/apikey). Never commit .env.

# Optional: use a local model instead (LLM_PROVIDER=ollama)
# ollama pull llama3.2

python scripts/build_index.py
uvicorn knowledge_assistant.api:app --reload --port 8000
```

Open http://localhost:8000, choose a role and enter its API key (`hr_key`, `finance_key` or `general_key`). A key that does not belong to the chosen role is rejected, and a missing, wrong or revoked key returns 401.

The Gemini free tier is rate limited, so a full run of the 44 evaluation questions may need pauses between requests.

### Ask a question

```bash
curl -s -X POST http://localhost:8000/ask \
  -H "Authorization: Bearer hr_key" \
  -H "Content-Type: application/json" \
  -d '{"question": "How many days of annual leave do employees get?"}'
```

## Docker

Set `GEMINI_API_KEY` in `.env` (Compose reads it from there), then:

```bash
docker compose up --build
```

Open http://localhost:8000 for the web UI. To use Ollama instead, set `LLM_PROVIDER=ollama` in `.env`, run Ollama on the host (`ollama serve`), and start Compose the same way.

Optional bundled Ollama:

```bash
docker compose --profile ollama up --build
docker exec -it <ollama-container> ollama pull llama3.2
```

## MCP (Cursor / Claude Desktop)

Cursor does **not** inherit your shell `PATH`. Using `"command": "python"` often fails with `spawn python ENOENT` on macOS — point `command` at the project venv interpreter (absolute path).

```json
{
  "mcpServers": {
    "secure-knowledge-assistant": {
      "command": "/Users/anshuljain/Projects/secure-knowledge-assistant/.venv/bin/python",
      "args": ["-m", "knowledge_assistant.mcp_server"],
      "cwd": "/Users/anshuljain/Projects/secure-knowledge-assistant",
      "env": {
        "PYTHONPATH": "/Users/anshuljain/Projects/secure-knowledge-assistant"
      }
    }
  }
}
```

Run `python scripts/build_index.py` once before using search tools. Pass `api_key` on each tool call (e.g. `general_key`, `finance_key`).

## Evaluation

Retrieval and access-control smoke tests (no LLM):

```bash
python scripts/run_eval.py
```

Full Q&A scoring uses `/Users/anshuljain/Downloads/test_questions_all.md` as the answer key (do **not** index that file).

### Handbook chunking experiment (Part G)

```bash
HANDBOOK_CHUNK_LEVEL=section python scripts/build_index.py
# run Q15–35 via /ask, record citations

HANDBOOK_CHUNK_LEVEL=subsection python scripts/build_index.py
# repeat and compare
```

## Configuration

| Variable | Purpose |
|----------|---------|
| `LLM_PROVIDER` | `gemini` (set in `.env.example` and Compose), `ollama`, `openai`, `anthropic` |
| `GEMINI_API_KEY` / `GEMINI_CHAT_MODEL` | Gemini chat (default model `gemini-3.5-flash-lite`) |
| `OLLAMA_BASE_URL` / `OLLAMA_CHAT_MODEL` | Local chat |
| `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` | Optional cloud LLM |
| `EMBEDDING_PROVIDER` | `fastembed` (default) or `openai` |
| `HANDBOOK_CHUNK_LEVEL` | `section` (`##`) or `subsection` (`###`) |
| `API_KEYS` | Comma list `key:team` |
| `REVOKED_KEYS` | Comma-separated revoked keys |

## Project layout

```
knowledge_assistant/   # app code (ingest, index, agent, api, mcp)
data/sample_docs/      # 12 policy markdown files
scripts/               # build_index, run_eval
docs/architecture.md
```