"""MCP server — team is derived from api_key on every tool call."""

from mcp.server.mcpserver import MCPServer

from knowledge_assistant.service import (
    ServiceError,
    mcp_get_document_section,
    mcp_list_sources,
    mcp_search_knowledge,
)

mcp = MCPServer("secure-knowledge-assistant")


def _handle_error(exc: ServiceError) -> str:
    if exc.status_code == 401:
        return '{"error": "unauthorized", "status": 401}'
    return f'{{"error": "{exc.detail}"}}'


@mcp.tool()
def search_knowledge(query: str, api_key: str) -> str:
    """Search company knowledge visible to the API key's team."""
    import json

    try:
        return json.dumps(mcp_search_knowledge(query, api_key))
    except ServiceError as e:
        return _handle_error(e)


@mcp.tool()
def get_document_section(doc_id: str, section_slug: str, api_key: str) -> str:
    """Fetch one document section if the API key's team may access it."""
    import json

    try:
        return json.dumps(mcp_get_document_section(doc_id, section_slug, api_key))
    except ServiceError as e:
        return _handle_error(e)


@mcp.tool()
def list_sources(api_key: str) -> str:
    """List document titles and IDs visible to the API key's team."""
    import json

    try:
        return json.dumps(mcp_list_sources(api_key))
    except ServiceError as e:
        return _handle_error(e)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()