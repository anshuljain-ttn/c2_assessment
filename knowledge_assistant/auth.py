from dataclasses import dataclass

from fastapi import Header, HTTPException, status

from knowledge_assistant.config import get_settings


@dataclass(frozen=True)
class AuthContext:
    team: str
    key_id: str  # last 4 chars for audit only


class AuthenticationError(Exception):
    pass


def authenticate_api_key(raw_key: str | None) -> AuthContext:
    if not raw_key or not raw_key.strip():
        raise AuthenticationError("Missing or invalid API key")
    key = raw_key.strip()
    settings = get_settings()
    if key in settings.parse_revoked_keys():
        raise AuthenticationError("Missing or invalid API key")
    teams = settings.parse_api_keys()
    team = teams.get(key)
    if not team:
        raise AuthenticationError("Missing or invalid API key")
    key_id = key[-4:] if len(key) >= 4 else "****"
    return AuthContext(team=team, key_id=key_id)


def resolve_api_key(raw_key: str | None) -> AuthContext:
    try:
        return authenticate_api_key(raw_key)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc


def api_key_header(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> AuthContext:
    raw: str | None = None
    if x_api_key:
        raw = x_api_key
    elif authorization and authorization.lower().startswith("bearer "):
        raw = authorization[7:].strip()
    return resolve_api_key(raw)