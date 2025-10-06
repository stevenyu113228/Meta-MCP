"""Tests for database models and operations."""

import pytest
from sqlalchemy import select

from src.storage.models import Settings, MCPServer, Tool, ExecutionLog


@pytest.mark.asyncio
async def test_create_setting(session):
    """Test creating a setting."""
    setting = Settings(
        key="test.key",
        value="test value",
        encrypted=False,
    )
    session.add(setting)
    await session.commit()

    # Query back
    result = await session.execute(select(Settings).where(Settings.key == "test.key"))
    saved_setting = result.scalar_one()

    assert saved_setting.key == "test.key"
    assert saved_setting.value == "test value"
    assert saved_setting.encrypted is False


@pytest.mark.asyncio
async def test_create_mcp_server(session):
    """Test creating an MCP server."""
    server = MCPServer(
        id="test-server",
        name="Test Server",
        command="python",
        args='["-m", "test_server"]',
        env='{}',
        status="stopped",
    )
    session.add(server)
    await session.commit()

    # Query back
    result = await session.execute(select(MCPServer).where(MCPServer.id == "test-server"))
    saved_server = result.scalar_one()

    assert saved_server.name == "Test Server"
    assert saved_server.command == "python"
    assert saved_server.status == "stopped"


@pytest.mark.asyncio
async def test_create_tool_with_server(session):
    """Test creating a tool linked to MCP server."""
    # Create server first
    server = MCPServer(
        id="test-server",
        name="Test Server",
        command="python",
        args='[]',
        env='{}',
    )
    session.add(server)
    await session.commit()

    # Create tool
    tool = Tool(
        id="test-server_read_file",
        mcp_server_id="test-server",
        name="read_file",
        description="Read a file",
        category="filesystem",
        tags='["file", "read"]',
        schema='{"type": "object"}',
    )
    session.add(tool)
    await session.commit()

    # Query back with relationship
    result = await session.execute(
        select(Tool)
        .where(Tool.id == "test-server_read_file")
    )
    saved_tool = result.scalar_one()

    assert saved_tool.name == "read_file"
    assert saved_tool.mcp_server_id == "test-server"
    assert saved_tool.category == "filesystem"

    # Test relationship
    await session.refresh(saved_tool, ["mcp_server"])
    assert saved_tool.mcp_server.name == "Test Server"


@pytest.mark.asyncio
async def test_create_execution_log(session):
    """Test creating an execution log."""
    # Create server and tool first
    server = MCPServer(
        id="test-server",
        name="Test Server",
        command="python",
        args='[]',
        env='{}',
    )
    session.add(server)

    tool = Tool(
        id="test-server_read_file",
        mcp_server_id="test-server",
        name="read_file",
        description="Read a file",
        schema='{}',
    )
    session.add(tool)
    await session.commit()

    # Create execution log
    log = ExecutionLog(
        id="log-001",
        tool_id="test-server_read_file",
        mcp_server_id="test-server",
        parameters='{"path": "/test.txt"}',
        result='{"content": "test"}',
        status="success",
        execution_time_ms=150,
    )
    session.add(log)
    await session.commit()

    # Query back
    result = await session.execute(select(ExecutionLog).where(ExecutionLog.id == "log-001"))
    saved_log = result.scalar_one()

    assert saved_log.tool_id == "test-server_read_file"
    assert saved_log.status == "success"
    assert saved_log.execution_time_ms == 150


@pytest.mark.asyncio
async def test_cascade_delete_server(session):
    """Test that deleting server cascades to tools and logs."""
    # Create server with tool and log
    server = MCPServer(
        id="test-server",
        name="Test Server",
        command="python",
        args='[]',
        env='{}',
    )
    session.add(server)

    tool = Tool(
        id="test-server_tool",
        mcp_server_id="test-server",
        name="test_tool",
        description="Test",
        schema='{}',
    )
    session.add(tool)
    await session.commit()

    log = ExecutionLog(
        id="log-001",
        tool_id="test-server_tool",
        mcp_server_id="test-server",
        parameters='{}',
        status="success",
        execution_time_ms=100,
    )
    session.add(log)
    await session.commit()

    # Delete server
    await session.delete(server)
    await session.commit()

    # Check that tool and log are also deleted
    tools_result = await session.execute(select(Tool).where(Tool.id == "test-server_tool"))
    assert tools_result.scalar_one_or_none() is None

    logs_result = await session.execute(select(ExecutionLog).where(ExecutionLog.id == "log-001"))
    assert logs_result.scalar_one_or_none() is None
