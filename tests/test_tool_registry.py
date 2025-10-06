"""Tests for Tool Registry."""

import pytest
from sqlalchemy import select

from src.core.tool_registry import ToolRegistry
from src.storage.models import MCPServer, Tool


@pytest.mark.asyncio
async def test_register_tools(db):
    """Test registering tools for an MCP server."""
    # Create a server first
    async with db.get_session() as session:
        server = MCPServer(
            id="test-server",
            name="Test Server",
            command="python",
            args='[]',
            env='{}',
        )
        session.add(server)
        await session.commit()

    # Create tool registry
    registry = ToolRegistry(db.get_session)

    # Register tools
    tools = [
        {
            "name": "read_file",
            "description": "Read a file from the filesystem",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"}
                }
            }
        },
        {
            "name": "list_directory",
            "description": "List directory contents",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"}
                }
            }
        }
    ]

    count = await registry.register_tools("test-server", tools)
    assert count == 2

    # Verify tools were registered
    registered_tools = await registry.list_tools(server_id="test-server")
    assert len(registered_tools) == 2
    assert registered_tools[0].name in ["read_file", "list_directory"]


@pytest.mark.asyncio
async def test_get_tool(db):
    """Test getting a specific tool."""
    # Create server and register tools
    async with db.get_session() as session:
        server = MCPServer(
            id="test-server",
            name="Test Server",
            command="python",
            args='[]',
            env='{}',
        )
        session.add(server)
        await session.commit()

    registry = ToolRegistry(db.get_session)
    await registry.register_tools("test-server", [
        {
            "name": "test_tool",
            "description": "A test tool",
            "inputSchema": {}
        }
    ])

    # Get tool
    tool = await registry.get_tool("test-server_test_tool")
    assert tool is not None
    assert tool.name == "test_tool"
    assert tool.description == "A test tool"


@pytest.mark.asyncio
async def test_search_tools(db):
    """Test searching tools by keyword."""
    # Create server and register tools
    async with db.get_session() as session:
        server = MCPServer(
            id="test-server",
            name="Test Server",
            command="python",
            args='[]',
            env='{}',
        )
        session.add(server)
        await session.commit()

    registry = ToolRegistry(db.get_session)
    await registry.register_tools("test-server", [
        {"name": "read_file", "description": "Read a file", "inputSchema": {}},
        {"name": "write_file", "description": "Write to a file", "inputSchema": {}},
        {"name": "search_text", "description": "Search for text", "inputSchema": {}},
    ])

    # Search for "file"
    results = await registry.search_tools("file")
    assert len(results) >= 2
    assert any("file" in tool.name.lower() for tool in results)

    # Search for "search"
    results = await registry.search_tools("search")
    assert len(results) >= 1
    assert results[0].name == "search_text"


@pytest.mark.asyncio
async def test_mark_favorite(db):
    """Test marking a tool as favorite."""
    async with db.get_session() as session:
        server = MCPServer(
            id="test-server",
            name="Test Server",
            command="python",
            args='[]',
            env='{}',
        )
        session.add(server)
        await session.commit()

    registry = ToolRegistry(db.get_session)
    await registry.register_tools("test-server", [
        {"name": "test_tool", "description": "Test", "inputSchema": {}}
    ])

    # Mark as favorite
    success = await registry.mark_favorite("test-server_test_tool", True)
    assert success is True

    # Verify
    tool = await registry.get_tool("test-server_test_tool")
    assert tool.is_favorite is True

    # Unmark
    await registry.mark_favorite("test-server_test_tool", False)
    tool = await registry.get_tool("test-server_test_tool")
    assert tool.is_favorite is False


@pytest.mark.asyncio
async def test_increment_usage(db):
    """Test incrementing tool usage count."""
    async with db.get_session() as session:
        server = MCPServer(
            id="test-server",
            name="Test Server",
            command="python",
            args='[]',
            env='{}',
        )
        session.add(server)
        await session.commit()

    registry = ToolRegistry(db.get_session)
    await registry.register_tools("test-server", [
        {"name": "test_tool", "description": "Test", "inputSchema": {}}
    ])

    # Increment usage
    await registry.increment_usage("test-server_test_tool")
    await registry.increment_usage("test-server_test_tool")
    await registry.increment_usage("test-server_test_tool")

    # Verify
    tool = await registry.get_tool("test-server_test_tool")
    assert tool.usage_count == 3
    assert tool.last_used_at is not None


@pytest.mark.asyncio
async def test_get_categories(db):
    """Test getting all categories."""
    async with db.get_session() as session:
        server = MCPServer(
            id="test-server",
            name="Test Server",
            command="python",
            args='[]',
            env='{}',
        )
        session.add(server)
        await session.commit()

    registry = ToolRegistry(db.get_session)
    await registry.register_tools("test-server", [
        {"name": "read_file", "description": "Read file", "inputSchema": {}},
        {"name": "search_web", "description": "Search web", "inputSchema": {}},
    ])

    categories = await registry.get_categories()
    assert len(categories) > 0
    assert "filesystem" in categories or "search" in categories


@pytest.mark.asyncio
async def test_list_tools_by_category(db):
    """Test listing tools filtered by category."""
    async with db.get_session() as session:
        server = MCPServer(
            id="test-server",
            name="Test Server",
            command="python",
            args='[]',
            env='{}',
        )
        session.add(server)
        await session.commit()

    registry = ToolRegistry(db.get_session)
    await registry.register_tools("test-server", [
        {"name": "read_file", "description": "Read file", "inputSchema": {}},
        {"name": "write_file", "description": "Write file", "inputSchema": {}},
        {"name": "search_text", "description": "Search", "inputSchema": {}},
    ])

    # List filesystem tools
    filesystem_tools = await registry.list_tools(category="filesystem")
    assert len(filesystem_tools) >= 2

    # List search tools
    search_tools = await registry.list_tools(category="search")
    assert len(search_tools) >= 1


@pytest.mark.asyncio
async def test_get_favorites(db):
    """Test getting favorite tools."""
    async with db.get_session() as session:
        server = MCPServer(
            id="test-server",
            name="Test Server",
            command="python",
            args='[]',
            env='{}',
        )
        session.add(server)
        await session.commit()

    registry = ToolRegistry(db.get_session)
    await registry.register_tools("test-server", [
        {"name": "tool1", "description": "Tool 1", "inputSchema": {}},
        {"name": "tool2", "description": "Tool 2", "inputSchema": {}},
    ])

    # Mark one as favorite
    await registry.mark_favorite("test-server_tool1", True)

    # Get favorites
    favorites = await registry.get_favorites()
    assert len(favorites) == 1
    assert favorites[0].name == "tool1"


@pytest.mark.asyncio
async def test_get_tool_count(db):
    """Test getting tool count."""
    async with db.get_session() as session:
        server = MCPServer(
            id="test-server",
            name="Test Server",
            command="python",
            args='[]',
            env='{}',
        )
        session.add(server)
        await session.commit()

    registry = ToolRegistry(db.get_session)
    await registry.register_tools("test-server", [
        {"name": "tool1", "description": "Tool 1", "inputSchema": {}},
        {"name": "tool2", "description": "Tool 2", "inputSchema": {}},
        {"name": "tool3", "description": "Tool 3", "inputSchema": {}},
    ])

    count = await registry.get_tool_count(server_id="test-server")
    assert count == 3


@pytest.mark.asyncio
async def test_delete_tools_by_server(db):
    """Test deleting all tools for a server."""
    async with db.get_session() as session:
        server = MCPServer(
            id="test-server",
            name="Test Server",
            command="python",
            args='[]',
            env='{}',
        )
        session.add(server)
        await session.commit()

    registry = ToolRegistry(db.get_session)
    await registry.register_tools("test-server", [
        {"name": "tool1", "description": "Tool 1", "inputSchema": {}},
        {"name": "tool2", "description": "Tool 2", "inputSchema": {}},
    ])

    # Delete tools
    deleted_count = await registry.delete_tools_by_server("test-server")
    assert deleted_count == 2

    # Verify deletion
    count = await registry.get_tool_count(server_id="test-server")
    assert count == 0
