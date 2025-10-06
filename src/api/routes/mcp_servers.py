"""MCP Servers management API routes."""

import json
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.storage.database import Database
from src.storage.models import MCPServer
from src.core.client_manager import MCPClientManager
from src.core.tool_registry import ToolRegistry

router = APIRouter()


# Pydantic models
class MCPServerCreate(BaseModel):
    """Model for creating/updating MCP server."""

    name: str = Field(..., description="Server name")
    command: str = Field(..., description="Command to execute")
    args: List[str] = Field(default_factory=list, description="Command arguments")
    env: dict = Field(default_factory=dict, description="Environment variables")


class MCPServerResponse(BaseModel):
    """Response model for MCP server."""

    id: str
    name: str
    command: str
    args: List[str]
    env: dict
    status: str
    is_enabled: bool
    created_at: str
    updated_at: str
    last_health_check: Optional[str] = None
    tool_count: int = 0


class MCPServerStatusResponse(BaseModel):
    """Response for server status."""

    server_id: str
    status: str
    is_connected: bool
    message: str


# Dependency injection
def get_db():
    """Get database from app state."""
    from src.api.main import get_db as _get_db
    return _get_db()


def get_client_manager():
    """Get MCP Client Manager from app state."""
    from src.api.main import app
    if not hasattr(app.state, "mcp_client_manager"):
        app.state.mcp_client_manager = MCPClientManager()
    return app.state.mcp_client_manager


def get_tool_registry(db: Database = Depends(get_db)):
    """Get Tool Registry instance."""
    from src.api.main import app
    if not hasattr(app.state, "tool_registry"):
        app.state.tool_registry = ToolRegistry(db.get_session)
    return app.state.tool_registry


@router.get("/mcp-servers", response_model=List[MCPServerResponse])
async def list_servers(
    db: Database = Depends(get_db),
    tool_registry: ToolRegistry = Depends(get_tool_registry),
):
    """List all MCP servers."""
    async with db.get_session() as session:
        result = await session.execute(select(MCPServer))
        servers = result.scalars().all()

        response = []
        for server in servers:
            tool_count = await tool_registry.get_tool_count(server_id=server.id)

            response.append(MCPServerResponse(
                id=server.id,
                name=server.name,
                command=server.command,
                args=json.loads(server.args),
                env=json.loads(server.env),
                status=server.status,
                is_enabled=server.is_enabled,
                created_at=server.created_at.isoformat(),
                updated_at=server.updated_at.isoformat(),
                last_health_check=server.last_health_check.isoformat() if server.last_health_check else None,
                tool_count=tool_count,
            ))

        return response


@router.post("/mcp-servers", response_model=MCPServerResponse)
async def create_server(
    server_data: MCPServerCreate,
    db: Database = Depends(get_db),
):
    """Create a new MCP server."""
    async with db.get_session() as session:
        # Check if name already exists
        result = await session.execute(
            select(MCPServer).where(MCPServer.name == server_data.name)
        )
        existing = result.scalar_one_or_none()
        if existing:
            raise HTTPException(status_code=400, detail="Server name already exists")

        # Create server
        server_id = str(uuid.uuid4())[:8]
        server = MCPServer(
            id=server_id,
            name=server_data.name,
            command=server_data.command,
            args=json.dumps(server_data.args),
            env=json.dumps(server_data.env),
            status="stopped",
            is_enabled=True,
        )

        session.add(server)
        await session.commit()

        return MCPServerResponse(
            id=server.id,
            name=server.name,
            command=server.command,
            args=json.loads(server.args),
            env=json.loads(server.env),
            status=server.status,
            is_enabled=server.is_enabled,
            created_at=server.created_at.isoformat(),
            updated_at=server.updated_at.isoformat(),
            last_health_check=None,
            tool_count=0,
        )


@router.get("/mcp-servers/{server_id}", response_model=MCPServerResponse)
async def get_server(
    server_id: str,
    db: Database = Depends(get_db),
    tool_registry: ToolRegistry = Depends(get_tool_registry),
):
    """Get a specific MCP server."""
    async with db.get_session() as session:
        result = await session.execute(
            select(MCPServer).where(MCPServer.id == server_id)
        )
        server = result.scalar_one_or_none()

        if not server:
            raise HTTPException(status_code=404, detail="Server not found")

        tool_count = await tool_registry.get_tool_count(server_id=server.id)

        return MCPServerResponse(
            id=server.id,
            name=server.name,
            command=server.command,
            args=json.loads(server.args),
            env=json.loads(server.env),
            status=server.status,
            is_enabled=server.is_enabled,
            created_at=server.created_at.isoformat(),
            updated_at=server.updated_at.isoformat(),
            last_health_check=server.last_health_check.isoformat() if server.last_health_check else None,
            tool_count=tool_count,
        )


@router.delete("/mcp-servers/{server_id}")
async def delete_server(
    server_id: str,
    db: Database = Depends(get_db),
    client_manager: MCPClientManager = Depends(get_client_manager),
):
    """Delete an MCP server."""
    async with db.get_session() as session:
        result = await session.execute(
            select(MCPServer).where(MCPServer.id == server_id)
        )
        server = result.scalar_one_or_none()

        if not server:
            raise HTTPException(status_code=404, detail="Server not found")

        # Disconnect if connected
        if client_manager.is_connected(server_id):
            await client_manager.disconnect(server_id)

        # Delete server (cascade will delete tools and logs)
        await session.delete(server)
        await session.commit()

        return {"success": True, "message": f"Server {server_id} deleted"}


@router.post("/mcp-servers/{server_id}/start", response_model=MCPServerStatusResponse)
async def start_server(
    server_id: str,
    db: Database = Depends(get_db),
    client_manager: MCPClientManager = Depends(get_client_manager),
    tool_registry: ToolRegistry = Depends(get_tool_registry),
):
    """Start (connect to) an MCP server."""
    async with db.get_session() as session:
        result = await session.execute(
            select(MCPServer).where(MCPServer.id == server_id)
        )
        server = result.scalar_one_or_none()

        if not server:
            raise HTTPException(status_code=404, detail="Server not found")

        # Connect to server
        success = await client_manager.connect(
            server_id=server.id,
            command=server.command,
            args=json.loads(server.args),
            env=json.loads(server.env),
        )

        if not success:
            server.status = "error"
            await session.commit()
            return MCPServerStatusResponse(
                server_id=server_id,
                status="error",
                is_connected=False,
                message="Failed to connect to MCP server",
            )

        # Update server status
        server.status = "running"
        await session.commit()

        # Load tools from server
        try:
            tools = await client_manager.list_tools(server_id)
            await tool_registry.register_tools(server_id, tools)
        except Exception as e:
            return MCPServerStatusResponse(
                server_id=server_id,
                status="running",
                is_connected=True,
                message=f"Connected but failed to load tools: {str(e)}",
            )

        return MCPServerStatusResponse(
            server_id=server_id,
            status="running",
            is_connected=True,
            message=f"Connected successfully. Loaded {len(tools)} tools.",
        )


@router.post("/mcp-servers/{server_id}/stop", response_model=MCPServerStatusResponse)
async def stop_server(
    server_id: str,
    db: Database = Depends(get_db),
    client_manager: MCPClientManager = Depends(get_client_manager),
):
    """Stop (disconnect from) an MCP server."""
    async with db.get_session() as session:
        result = await session.execute(
            select(MCPServer).where(MCPServer.id == server_id)
        )
        server = result.scalar_one_or_none()

        if not server:
            raise HTTPException(status_code=404, detail="Server not found")

        # Disconnect from server
        await client_manager.disconnect(server_id)

        # Update server status
        server.status = "stopped"
        await session.commit()

        return MCPServerStatusResponse(
            server_id=server_id,
            status="stopped",
            is_connected=False,
            message="Disconnected successfully",
        )


@router.post("/mcp-servers/{server_id}/test", response_model=MCPServerStatusResponse)
async def test_server_connection(
    server_id: str,
    db: Database = Depends(get_db),
    client_manager: MCPClientManager = Depends(get_client_manager),
):
    """Test connection to an MCP server (temporary connection)."""
    async with db.get_session() as session:
        result = await session.execute(
            select(MCPServer).where(MCPServer.id == server_id)
        )
        server = result.scalar_one_or_none()

        if not server:
            raise HTTPException(status_code=404, detail="Server not found")

        # Try to connect temporarily
        test_id = f"{server_id}_test"
        success = await client_manager.connect(
            server_id=test_id,
            command=server.command,
            args=json.loads(server.args),
            env=json.loads(server.env),
        )

        if not success:
            return MCPServerStatusResponse(
                server_id=server_id,
                status="error",
                is_connected=False,
                message="Connection test failed",
            )

        # Try to list tools
        try:
            tools = await client_manager.list_tools(test_id)
            tool_count = len(tools)
        except Exception as e:
            tool_count = 0

        # Disconnect test connection
        await client_manager.disconnect(test_id)

        return MCPServerStatusResponse(
            server_id=server_id,
            status="ok",
            is_connected=False,
            message=f"Connection test successful. Found {tool_count} tools.",
        )
