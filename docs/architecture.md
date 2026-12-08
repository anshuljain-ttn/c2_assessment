# Architecture

```mermaid
flowchart TB
  subgraph clients [Clients]
    MCP[MCP Client / Claude]
    HTTP[Company apps POST /ask]
  end

  subgraph server [Secure Knowledge Assistant]
    AUTH[API key to team mapping]
    MCP_S[MCP tools]
    API[FastAPI /ask]
    AGENT[LangGraph agent]
    RET[Retrieval plus rerank]
    AC[Access filter server-side]
    IDX[(Vector index on disk)]
    LOG[(Audit JSONL)]
  end

  subgraph models [Models]
    EMB[FastEmbed / OpenAI embeddings]
    LLM[Ollama / OpenAI / Anthropic]
  end

  MCP --> MCP_S
  HTTP --> API
  MCP_S --> AUTH
  API --> AUTH
  AUTH --> MCP_S
  API --> AGENT
  MCP_S --> RET
  AGENT --> RET
  RET --> AC
  AC --> IDX
  RET --> EMB
  AGENT --> LLM
  MCP_S --> LOG
  API --> LOG
```

## Access control

Team is taken only from the API key. Every query path filters chunks and documents before results are returned. Restricted and missing resources share the same `Not found.` response.

## Agent graph

```mermaid
flowchart LR
  R[retrieve] --> C{sufficient?}
  C -->|yes| A[answer with citation]
  C -->|no, first pass| W[rewrite query once]
  W --> R
  C -->|no, after rewrite| X[I don't know]
```