"""Tools API routes with semantic search."""

import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from src.storage.database import Database
from src.core.tool_registry import ToolRegistry
from src.core.embeddings import EmbeddingService
from src.mcp_server.config import ConfigManager

router = APIRouter()


# Pydantic models
class ToolResponse(BaseModel):
    """Response model for tool."""

    id: str
    mcp_server_id: str
    name: str
    description: str
    category: Optional[str]
    tags: List[str]
    schema: dict
    is_favorite: bool
    usage_count: int
    last_used_at: Optional[str] = None


class ToolSearchResponse(BaseModel):
    """Response for tool search."""

    query: str
    results: List[ToolResponse]
    search_type: str  # "semantic" or "keyword"
    count: int


class ToggleFavoriteRequest(BaseModel):
    """Request to toggle favorite status."""

    is_favorite: bool


# Dependencies
def get_db():
    """Get database from app state."""
    from src.api.main import get_db as _get_db
    return _get_db()


def get_tool_registry(db: Database = Depends(get_db)):
    """Get Tool Registry instance."""
    from src.api.main import app
    if not hasattr(app.state, "tool_registry"):
        app.state.tool_registry = ToolRegistry(db.get_session)
    return app.state.tool_registry


def get_embedding_service(db: Database = Depends(get_db)):
    """Get Embedding Service instance."""
    from src.api.main import app
    if not hasattr(app.state, "embedding_service"):
        config_manager = ConfigManager(db.get_session)
        app.state.embedding_service = EmbeddingService(config_manager)
    return app.state.embedding_service


def _tool_to_response(tool) -> ToolResponse:
    """Convert Tool model to ToolResponse."""
    return ToolResponse(
        id=tool.id,
        mcp_server_id=tool.mcp_server_id,
        name=tool.name,
        description=tool.description,
        category=tool.category,
        tags=json.loads(tool.tags),
        schema=json.loads(tool.schema),
        is_favorite=tool.is_favorite,
        usage_count=tool.usage_count,
        last_used_at=tool.last_used_at.isoformat() if tool.last_used_at else None,
    )


@router.get("/tools", response_model=List[ToolResponse])
async def list_tools(
    server_id: Optional[str] = Query(None, description="Filter by MCP server"),
    category: Optional[str] = Query(None, description="Filter by category"),
    favorites_only: bool = Query(False, description="Only show favorites"),
    tool_registry: ToolRegistry = Depends(get_tool_registry),
):
    """List all tools with optional filtering."""
    tools = await tool_registry.list_tools(
        server_id=server_id,
        category=category,
        favorites_only=favorites_only,
    )

    return [_tool_to_response(tool) for tool in tools]


@router.get("/tools/search", response_model=ToolSearchResponse)
async def search_tools(
    q: str = Query(..., description="Search query"),
    limit: int = Query(10, description="Maximum number of results", ge=1, le=50),
    use_semantic: bool = Query(True, description="Use semantic search if available"),
    category: Optional[str] = Query(None, description="Filter by category"),
    tool_registry: ToolRegistry = Depends(get_tool_registry),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
):
    """Search tools using semantic or keyword search."""
    search_type = "keyword"
    tool_ids = []

    # Try semantic search first if enabled
    if use_semantic and embedding_service.is_initialized():
        try:
            tool_ids = await embedding_service.search_tools(
                query=q,
                limit=limit,
                filter_category=category,
            )
            search_type = "semantic"
        except Exception:
            # Fall back to keyword search
            pass

    # Fall back to keyword search if semantic search failed or not enabled
    if not tool_ids:
        tools = await tool_registry.search_tools(query=q, limit=limit)

        # Filter by category if specified
        if category:
            tools = [t for t in tools if t.category == category]

        return ToolSearchResponse(
            query=q,
            results=[_tool_to_response(tool) for tool in tools],
            search_type="keyword",
            count=len(tools),
        )

    # Get tool details for semantic search results
    tools = []
    for tool_id in tool_ids:
        tool = await tool_registry.get_tool(tool_id)
        if tool:
            tools.append(tool)

    return ToolSearchResponse(
        query=q,
        results=[_tool_to_response(tool) for tool in tools],
        search_type=search_type,
        count=len(tools),
    )


@router.get("/tools/{tool_id}", response_model=ToolResponse)
async def get_tool(
    tool_id: str,
    tool_registry: ToolRegistry = Depends(get_tool_registry),
):
    """Get a specific tool by ID."""
    tool = await tool_registry.get_tool(tool_id)

    if not tool:
        raise HTTPException(status_code=404, detail="Tool not found")

    return _tool_to_response(tool)


@router.post("/tools/{tool_id}/favorite")
async def toggle_favorite(
    tool_id: str,
    request: ToggleFavoriteRequest,
    tool_registry: ToolRegistry = Depends(get_tool_registry),
):
    """Toggle favorite status of a tool."""
    success = await tool_registry.mark_favorite(tool_id, request.is_favorite)

    if not success:
        raise HTTPException(status_code=404, detail="Tool not found")

    return {
        "success": True,
        "tool_id": tool_id,
        "is_favorite": request.is_favorite,
    }


@router.get("/tools/categories/list", response_model=List[str])
async def list_categories(
    tool_registry: ToolRegistry = Depends(get_tool_registry),
):
    """List all tool categories."""
    categories = await tool_registry.get_categories()
    return categories


@router.get("/tools/favorites/list", response_model=List[ToolResponse])
async def list_favorites(
    tool_registry: ToolRegistry = Depends(get_tool_registry),
):
    """List all favorite tools."""
    tools = await tool_registry.get_favorites()
    return [_tool_to_response(tool) for tool in tools]
