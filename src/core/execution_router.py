"""Execution Router for routing tool calls to appropriate MCP servers."""

import time
from typing import Any, Dict

from src.core.client_manager import MCPClientManager
from src.core.tool_registry import ToolRegistry
from src.core.logger import ExecutionLogger, logger


class ExecutionRouter:
    """Routes tool execution requests to appropriate MCP servers."""

    def __init__(
        self,
        client_manager: MCPClientManager,
        tool_registry: ToolRegistry,
        execution_logger: ExecutionLogger,
    ):
        """
        Initialize Execution Router.

        Args:
            client_manager: MCP client manager instance
            tool_registry: Tool registry instance
            execution_logger: Execution logger instance
        """
        self.client_manager = client_manager
        self.tool_registry = tool_registry
        self.execution_logger = execution_logger

    async def execute(
        self,
        tool_id: str,
        parameters: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute a tool by routing to the appropriate MCP server.

        Args:
            tool_id: Tool identifier (format: {server_id}_{tool_name})
            parameters: Tool parameters

        Returns:
            Execution result with metadata

        Raises:
            ValueError: If tool not found or server not connected
            Exception: If tool execution fails
        """
        # Parse tool_id to get server_id and tool_name
        parts = tool_id.split("_", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid tool_id format: {tool_id}")

        server_id, tool_name = parts

        # Get tool metadata
        tool = await self.tool_registry.get_tool(tool_id)
        if not tool:
            raise ValueError(f"Tool not found: {tool_id}")

        # Check if server is connected
        if not self.client_manager.is_connected(server_id):
            raise ValueError(f"Server not connected: {server_id}")

        # Execute tool
        start_time = time.time()
        result = None
        error_message = None
        serialized_result = None

        try:
            # Call MCP server
            result = await self.client_manager.execute_tool(
                server_id=server_id,
                tool_name=tool_name,
                parameters=parameters,
            )

            # Convert CallToolResult to serializable format immediately
            if result:
                if hasattr(result, 'content'):
                    # Extract content from CallToolResult
                    serialized_result = []
                    for item in result.content:
                        if hasattr(item, 'text'):
                            serialized_result.append({"type": "text", "text": item.text})
                        elif hasattr(item, 'data'):
                            serialized_result.append({"type": "image", "data": item.data})
                        else:
                            serialized_result.append(str(item))
                else:
                    serialized_result = str(result)

            # Update usage statistics
            await self.tool_registry.increment_usage(tool_id)

            logger.info(
                "Tool executed successfully",
                tool_id=tool_id,
                server_id=server_id,
                tool_name=tool_name,
            )

        except Exception as e:
            error_message = str(e)
            logger.error(
                "Tool execution failed",
                tool_id=tool_id,
                server_id=server_id,
                tool_name=tool_name,
                error=error_message,
            )
            raise

        finally:
            # Calculate execution time
            execution_time_ms = int((time.time() - start_time) * 1000)

            # Log execution (use serialized_result for logging)
            await self.execution_logger.log_execution(
                tool_id=tool_id,
                mcp_server_id=server_id,
                parameters=parameters,
                result=serialized_result,
                error_message=error_message,
                execution_time_ms=execution_time_ms,
            )

        return {
            "tool_id": tool_id,
            "tool_name": tool_name,
            "server_id": server_id,
            "result": serialized_result,
            "execution_time_ms": execution_time_ms,
            "success": error_message is None,
        }

    async def validate_parameters(
        self,
        tool_id: str,
        parameters: Dict[str, Any],
    ) -> bool:
        """
        Validate parameters against tool schema.

        Args:
            tool_id: Tool identifier
            parameters: Parameters to validate

        Returns:
            True if valid, False otherwise

        Note:
            Currently does basic validation. Can be enhanced with JSON schema validation.
        """
        tool = await self.tool_registry.get_tool(tool_id)
        if not tool:
            return False

        # TODO: Implement full JSON schema validation
        # For now, just check if parameters is a dict
        return isinstance(parameters, dict)
