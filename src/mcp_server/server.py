"""Meta-MCP Server - Main MCP server implementation."""

import asyncio
import logging

from mcp.server import Server
from mcp.server.stdio import stdio_server

from src.storage.database import Database
from src.core.client_manager import MCPClientManager
from src.core.tool_registry import ToolRegistry
from src.core.execution_router import ExecutionRouter
from src.core.embeddings import EmbeddingService
from src.core.logger import ExecutionLogger
from src.core.query_optimizer import QueryOptimizer
from src.mcp_server.config import ConfigManager
from src.mcp_server.tools import get_meta_mcp_tools, MetaMCPTools

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    """Run the Meta-MCP server."""
    logger.info("Starting Meta-MCP Server...")

    # Initialize database
    db = Database("sqlite+aiosqlite:///./data/meta_mcp.db", echo=False)
    await db.init_db()

    # Initialize components
    config_manager = ConfigManager(db.get_session)
    client_manager = MCPClientManager()
    tool_registry = ToolRegistry(db.get_session)
    execution_logger = ExecutionLogger(db.get_session)
    execution_router = ExecutionRouter(client_manager, tool_registry, execution_logger)
    embedding_service = EmbeddingService(config_manager)
    query_optimizer = QueryOptimizer(config_manager)

    # Initialize services
    await embedding_service.initialize()
    await query_optimizer.initialize()

    # Auto-start enabled MCP servers from database
    logger.info("Loading MCP servers from database...")
    async with db.get_session() as session:
        from sqlalchemy import select
        from src.storage.models import MCPServer
        import json

        result = await session.execute(
            select(MCPServer).where(MCPServer.is_enabled == True)
        )
        servers = result.scalars().all()

        for server in servers:
            try:
                logger.info(f"Starting MCP server: {server.name} (id={server.id})")
                args = json.loads(server.args)
                env = json.loads(server.env) if server.env else {}

                # Attempt to connect
                connected = await client_manager.connect(
                    server_id=server.id,
                    command=server.command,
                    args=args,
                    env=env
                )

                if not connected:
                    logger.warning(f"⚠ MCP server {server.name} failed to connect")
                    continue

                # Load tools from this server
                try:
                    client_session = client_manager.clients.get(server.id)
                    if client_session:
                        tools_list = await client_session.list_tools()
                        # Convert tools to dict format
                        tools_dict = [
                            {
                                'name': tool.name,
                                'description': tool.description,
                                'inputSchema': tool.inputSchema
                            }
                            for tool in tools_list.tools
                        ]
                        # Register tools in registry
                        await tool_registry.register_tools(
                            server_id=server.id,
                            tools=tools_dict
                        )
                        tool_count = len(tools_dict)

                        # Generate embeddings for the tools (if embedding service is available)
                        if embedding_service.is_ready():
                            logger.info(f"Generating embeddings for {tool_count} tools from {server.name}...")
                            for tool_dict in tools_dict:
                                tool_id = f"{server.id}_{tool_dict['name']}"
                                await embedding_service.add_tool(
                                    tool_id=tool_id,
                                    name=tool_dict['name'],
                                    description=tool_dict['description'],
                                    category=None  # Will be extracted by embedding service
                                )
                            logger.info(f"✓ Embeddings generated for {tool_count} tools")
                        else:
                            logger.warning(f"⚠ Embedding service not ready, skipping embeddings for {server.name}")

                        logger.info(f"✓ MCP server started: {server.name} ({tool_count} tools loaded)")
                    else:
                        logger.warning(f"⚠ Could not get client for {server.name}")
                except Exception as e:
                    logger.error(f"Failed to load tools from {server.name}: {e}")
            except Exception as e:
                logger.error(f"✗ Failed to start MCP server {server.name}: {e}", exc_info=True)

    # Create tool implementations
    tool_impl = MetaMCPTools(tool_registry, embedding_service, execution_router, query_optimizer)

    # Create MCP server
    server = Server("meta-mcp")

    # Register tools
    tools = get_meta_mcp_tools()

    @server.list_tools()
    async def list_tools():
        """List all available tools."""
        return tools

    @server.call_tool()
    async def call_tool(name: str, arguments: dict):
        """Handle tool calls."""
        logger.info(f"Tool called: {name}")

        if name == "search_tools":
            return await tool_impl.search_tools(arguments)
        elif name == "get_tool_details":
            return await tool_impl.get_tool_details(arguments)
        elif name == "execute_tool":
            return await tool_impl.execute_tool(arguments)
        elif name == "list_categories":
            return await tool_impl.list_categories(arguments)
        elif name == "get_favorites":
            return await tool_impl.get_favorites(arguments)
        else:
            raise ValueError(f"Unknown tool: {name}")

    # Run server
    logger.info("Meta-MCP Server is ready")
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
