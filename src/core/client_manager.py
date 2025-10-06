"""MCP Client Manager for managing connections to downstream MCP servers."""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
import json

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = logging.getLogger(__name__)


class MCPClientManager:
    """Manages connections to multiple MCP servers."""

    def __init__(self):
        """Initialize MCP Client Manager."""
        self.clients: Dict[str, ClientSession] = {}
        self._client_contexts: Dict[str, Any] = {}  # Store context managers
        self._server_params: Dict[str, StdioServerParameters] = {}

    async def connect(
        self,
        server_id: str,
        command: str,
        args: List[str],
        env: Optional[Dict[str, str]] = None,
    ) -> bool:
        """
        Connect to an MCP server.

        Args:
            server_id: Unique server identifier
            command: Command to execute (e.g., "npx", "python")
            args: Command arguments
            env: Environment variables

        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Create server parameters
            server_params = StdioServerParameters(
                command=command,
                args=args,
                env=env or {},
            )

            # Store parameters for reconnection
            self._server_params[server_id] = server_params

            # Create stdio client context
            stdio = stdio_client(server_params)
            read, write = await stdio.__aenter__()

            # Create client session
            session = ClientSession(read, write)
            await session.__aenter__()

            # Initialize session
            await session.initialize()

            # Store session and context
            self.clients[server_id] = session
            self._client_contexts[server_id] = stdio

            logger.info(f"Connected to MCP server: {server_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to connect to MCP server {server_id}: {e}")
            return False

    async def disconnect(self, server_id: str) -> bool:
        """
        Disconnect from an MCP server.

        Args:
            server_id: Server identifier

        Returns:
            True if disconnected successfully
        """
        try:
            if server_id in self.clients:
                session = self.clients[server_id]
                await session.__aexit__(None, None, None)
                del self.clients[server_id]

            if server_id in self._client_contexts:
                context = self._client_contexts[server_id]
                await context.__aexit__(None, None, None)
                del self._client_contexts[server_id]

            if server_id in self._server_params:
                del self._server_params[server_id]

            logger.info(f"Disconnected from MCP server: {server_id}")
            return True

        except Exception as e:
            logger.error(f"Error disconnecting from {server_id}: {e}")
            return False

    async def reconnect(self, server_id: str) -> bool:
        """
        Reconnect to an MCP server.

        Args:
            server_id: Server identifier

        Returns:
            True if reconnected successfully
        """
        if server_id not in self._server_params:
            logger.error(f"No parameters stored for server {server_id}")
            return False

        # Disconnect if currently connected
        if server_id in self.clients:
            await self.disconnect(server_id)

        # Reconnect with stored parameters
        params = self._server_params[server_id]
        return await self.connect(
            server_id,
            params.command,
            params.args,
            params.env,
        )

    async def list_tools(self, server_id: str) -> List[Dict[str, Any]]:
        """
        List all tools available from an MCP server.

        Args:
            server_id: Server identifier

        Returns:
            List of tool definitions
        """
        if server_id not in self.clients:
            raise ValueError(f"Server {server_id} not connected")

        try:
            session = self.clients[server_id]
            result = await session.list_tools()

            # Convert to dict format
            tools = []
            for tool in result.tools:
                tools.append({
                    "name": tool.name,
                    "description": tool.description or "",
                    "inputSchema": tool.inputSchema,
                })

            logger.info(f"Listed {len(tools)} tools from {server_id}")
            return tools

        except Exception as e:
            logger.error(f"Error listing tools from {server_id}: {e}")
            raise

    async def execute_tool(
        self,
        server_id: str,
        tool_name: str,
        parameters: Dict[str, Any],
    ) -> Any:
        """
        Execute a tool on an MCP server.

        Args:
            server_id: Server identifier
            tool_name: Name of the tool to execute
            parameters: Tool parameters

        Returns:
            Tool execution result
        """
        if server_id not in self.clients:
            raise ValueError(f"Server {server_id} not connected")

        try:
            session = self.clients[server_id]

            # Execute tool
            result = await session.call_tool(tool_name, parameters)

            logger.info(f"Executed tool {tool_name} on {server_id}")
            return result

        except Exception as e:
            logger.error(f"Error executing tool {tool_name} on {server_id}: {e}")
            raise

    async def health_check(self, server_id: str) -> bool:
        """
        Check if connection to MCP server is healthy.

        Args:
            server_id: Server identifier

        Returns:
            True if healthy, False otherwise
        """
        if server_id not in self.clients:
            return False

        try:
            # Try to list tools as a health check
            await self.list_tools(server_id)
            return True

        except Exception as e:
            logger.warning(f"Health check failed for {server_id}: {e}")
            return False

    async def get_connected_servers(self) -> List[str]:
        """
        Get list of currently connected server IDs.

        Returns:
            List of server IDs
        """
        return list(self.clients.keys())

    async def disconnect_all(self) -> None:
        """Disconnect from all MCP servers."""
        server_ids = list(self.clients.keys())
        for server_id in server_ids:
            await self.disconnect(server_id)

        logger.info("Disconnected from all MCP servers")

    def is_connected(self, server_id: str) -> bool:
        """
        Check if connected to a specific server.

        Args:
            server_id: Server identifier

        Returns:
            True if connected
        """
        return server_id in self.clients
