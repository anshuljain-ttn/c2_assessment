from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from knowledge_assistant.auth import AuthContext, api_key_header
from knowledge_assistant.config import get_settings
from knowledge_assistant.index_store import get_index
from knowledge_assistant.ingest import build_all_chunks
from knowledge_assistant.service import http_ask, http_whoami

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Secure Knowledge Assistant", version="0.1.0")


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)


class AskResponse(BaseModel):
    answer: str
    citations: list[dict]


class MeResponse(BaseModel):
    team: str


@app.on_event("startup")
def startup_build_index() -> None:
    settings = get_settings()
    if get_index().count() == 0:
        get_index().rebuild(build_all_chunks(settings.data_dir))


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/me", response_model=MeResponse)
def me(auth: AuthContext = Depends(api_key_header)) -> MeResponse:
    return MeResponse(**http_whoami(auth))


@app.post("/ask", response_model=AskResponse)
def ask(
    body: AskRequest,
    auth: AuthContext = Depends(api_key_header),
) -> AskResponse:
    try:
        result = http_ask(body.question, auth)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    return AskResponse(**result)