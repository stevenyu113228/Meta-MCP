"""MCP Tools definitions for Meta-MCP Server.

This module defines the tools that Meta-MCP exposes to AI agents.
"""

from typing import Any, Dict, List

from mcp.types import Tool, TextContent


# Tool schemas
SEARCH_TOOLS_SCHEMA = {
    "type": "object",
    "properties": {
        "query": {
            "type": "string",
            "description": "Search query (natural language or keywords)",
        },
        "limit": {
            "type": "integer",
            "description": "Maximum number of results to return",
            "default": 5,
            "minimum": 1,
            "maximum": 20,
        },
        "use_semantic": {
            "type": "boolean",
            "description": "Use semantic search if available (default: true)",
            "default": True,
        },
    },
    "required": ["query"],
}

GET_TOOL_DETAILS_SCHEMA = {
    "type": "object",
    "properties": {
        "tool_ids": {
            "type": "array",
            "items": {"type": "string"},
            "description": "List of tool IDs to get details for",
        }
    },
    "required": ["tool_ids"],
}

EXECUTE_TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "tool_id": {
            "type": "string",
            "description": "ID of the tool to execute (format: server_id_tool_name)",
        },
        "parameters": {
            "type": "object",
            "description": "Tool parameters as JSON object",
        },
    },
    "required": ["tool_id", "parameters"],
}

LIST_CATEGORIES_SCHEMA = {
    "type": "object",
    "properties": {},
}

GET_FAVORITES_SCHEMA = {
    "type": "object",
    "properties": {},
}


# Tool definitions
def get_meta_mcp_tools() -> List[Tool]:
    """
    Get all Meta-MCP tools.

    Returns:
        List of Tool definitions
    """
    return [
        Tool(
            name="search_tools",
            description=(
                "Search for MCP tools using CONCISE keywords (1-3 words max). "
                "Returns tool IDs, names, and descriptions. "
                "\n\n"
                "USAGE TIPS:\n"
                "✓ Use short, specific keywords: 'nmap', 'port scan', 'api test'\n"
                "✗ Avoid verbose queries: 'nmap network scan port scanning vulnerability detection'\n"
                "\n"
                "RECOMMENDED WORKFLOW:\n"
                "1. Search with simple keywords → Get tool_id\n"
                "2. Use get_tool_details to understand parameters\n"
                "3. Execute with execute_tool using correct parameters\n"
                "\n"
                "Tool IDs format: {server_id}_{tool_name} (e.g., 'ad011f54_nmap_scan')\n"
                "Supports semantic search (AI embeddings) and keyword search."
            ),
            inputSchema=SEARCH_TOOLS_SCHEMA,
        ),
        Tool(
            name="get_tool_details",
            description=(
                "Get full schema and parameters for specific tools. "
                "Use after search_tools to understand exact parameters before execution. "
                "\n\n"
                "WHEN TO USE:\n"
                "- Need to know required/optional parameters\n"
                "- Want to see parameter types and constraints\n"
                "- Unsure about parameter format\n"
                "\n"
                "INPUT: Array of tool_ids from search_tools\n"
                "OUTPUT: Complete tool schemas with inputSchema details"
            ),
            inputSchema=GET_TOOL_DETAILS_SCHEMA,
        ),
        Tool(
            name="execute_tool",
            description=(
                "Execute a discovered MCP tool with specified parameters. "
                "Returns execution results, timing information, and status. "
                "\n\n"
                "REQUIREMENTS:\n"
                "- tool_id: From search_tools (format: {server_id}_{tool_name})\n"
                "- parameters: Object matching the tool's inputSchema\n"
                "\n"
                "BEST PRACTICES:\n"
                "1. Always search_tools first to get valid tool_id\n"
                "2. Use get_tool_details to understand required parameters\n"
                "3. Provide parameters exactly as specified in the schema\n"
                "4. Check the response for success status and results\n"
                "\n"
                "EXAMPLE:\n"
                "tool_id: 'ad011f54_nmap_scan'\n"
                "parameters: {'target': '1.1.1.1', 'ports': '1-1000'}\n"
                "\n"
                "Returns: Serialized result with execution time and status."
            ),
            inputSchema=EXECUTE_TOOL_SCHEMA,
        ),
        Tool(
            name="list_categories",
            description=(
                "List all tool categories to help with discovery. "
                "\n\n"
                "COMMON CATEGORIES:\n"
                "- network: Network scanning, probing, HTTP testing\n"
                "- general: General tools (nmap, masscan, etc.)\n"
                "- filesystem: File operations\n"
                "- database: Database operations\n"
                "- search: Search and discovery\n"
                "\n"
                "USE CASE: When unsure what tools are available, list categories first, "
                "then search within relevant categories."
            ),
            inputSchema=LIST_CATEGORIES_SCHEMA,
        ),
        Tool(
            name="get_favorites",
            description=(
                "Get frequently used or favorite tools for quick access. "
                "\n\n"
                "BENEFITS:\n"
                "- Skip searching for common tasks\n"
                "- Discover most useful tools\n"
                "- Quick access to proven tools\n"
                "\n"
                "Returns tools marked as favorites or with high usage counts."
            ),
            inputSchema=GET_FAVORITES_SCHEMA,
        ),
    ]


# Tool implementations
class MetaMCPTools:
    """Implementation of Meta-MCP tools."""

    def __init__(self, tool_registry, embedding_service, execution_router, query_optimizer):
        """
        Initialize Meta-MCP tools.

        Args:
            tool_registry: ToolRegistry instance
            embedding_service: EmbeddingService instance
            execution_router: ExecutionRouter instance
            query_optimizer: QueryOptimizer instance
        """
        self.tool_registry = tool_registry
        self.embedding_service = embedding_service
        self.execution_router = execution_router
        self.query_optimizer = query_optimizer

    async def search_tools(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """
        Search for tools with LLM-optimized query.

        Args:
            arguments: Tool arguments (query, limit, use_semantic)

        Returns:
            Search results as TextContent
        """
        import json

        original_query = arguments["query"]
        limit = arguments.get("limit", 5)
        use_semantic = arguments.get("use_semantic", True)

        results = []
        search_type = "keyword"
        optimized_keywords = [original_query]

        # STAGE 1: LLM Query Optimization
        if self.query_optimizer.is_ready():
            try:
                optimized_keywords = await self.query_optimizer.optimize_query(
                    original_query,
                    max_keywords=3
                )
                search_type = "llm-optimized"
            except Exception as e:
                # Fallback to original query
                optimized_keywords = [original_query]

        # STAGE 2: Semantic Search with Optimized Query
        if use_semantic and self.embedding_service.is_initialized():
            try:
                # Search with each optimized keyword and merge results
                all_tool_ids = set()
                for keyword in optimized_keywords:
                    tool_ids = await self.embedding_service.search_tools(keyword, limit)
                    all_tool_ids.update(tool_ids)

                # Convert to list and limit
                tool_ids_list = list(all_tool_ids)[:limit]

                if tool_ids_list:
                    search_type = "llm-optimized + semantic"

                # Get tool details
                for tool_id in tool_ids_list:
                    tool = await self.tool_registry.get_tool(tool_id)
                    if tool:
                        results.append({
                            "id": tool.id,
                            "name": tool.name,
                            "description": tool.description,
                            "category": tool.category,
                            "usage_count": tool.usage_count,
                        })
            except Exception:
                # Fall back to keyword search
                pass

        # STAGE 3: Keyword Search Fallback
        if not results:
            # Try keyword search with optimized queries
            for keyword in optimized_keywords:
                tools = await self.tool_registry.search_tools(keyword, limit)
                results.extend([
                    {
                        "id": tool.id,
                        "name": tool.name,
                        "description": tool.description,
                        "category": tool.category,
                        "usage_count": tool.usage_count,
                    }
                    for tool in tools
                ])

            # Remove duplicates and limit
            seen = set()
            unique_results = []
            for r in results:
                if r["id"] not in seen:
                    seen.add(r["id"])
                    unique_results.append(r)
            results = unique_results[:limit]
            search_type = "llm-optimized + keyword"

        response_text = json.dumps({
            "original_query": original_query,
            "optimized_keywords": optimized_keywords,
            "search_type": search_type,
            "count": len(results),
            "tools": results,
        }, indent=2)

        return [TextContent(type="text", text=response_text)]

    async def get_tool_details(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """
        Get detailed information for specific tools.

        Args:
            arguments: Tool arguments (tool_ids)

        Returns:
            Tool details as TextContent
        """
        import json

        tool_ids = arguments["tool_ids"]
        tools_details = []

        for tool_id in tool_ids:
            tool = await self.tool_registry.get_tool(tool_id)
            if tool:
                tools_details.append({
                    "id": tool.id,
                    "name": tool.name,
                    "description": tool.description,
                    "category": tool.category,
                    "mcp_server_id": tool.mcp_server_id,
                    "schema": json.loads(tool.schema),
                    "is_favorite": tool.is_favorite,
                    "usage_count": tool.usage_count,
                })

        response_text = json.dumps({
            "requested": len(tool_ids),
            "found": len(tools_details),
            "tools": tools_details,
        }, indent=2)

        return [TextContent(type="text", text=response_text)]

    async def execute_tool(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """
        Execute a tool.

        Args:
            arguments: Tool arguments (tool_id, parameters)

        Returns:
            Execution result as TextContent
        """
        import json

        tool_id = arguments["tool_id"]
        parameters = arguments["parameters"]

        try:
            result = await self.execution_router.execute(tool_id, parameters)

            response_text = json.dumps({
                "success": result["success"],
                "tool_id": tool_id,
                "tool_name": result["tool_name"],
                "result": result["result"],
                "execution_time_ms": result["execution_time_ms"],
            }, indent=2)

        except Exception as e:
            response_text = json.dumps({
                "success": False,
                "tool_id": tool_id,
                "error": str(e),
            }, indent=2)

        return [TextContent(type="text", text=response_text)]

    async def list_categories(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """
        List all tool categories.

        Args:
            arguments: Tool arguments (none)

        Returns:
            Categories list as TextContent
        """
        import json

        categories = await self.tool_registry.get_categories()

        response_text = json.dumps({
            "count": len(categories),
            "categories": categories,
        }, indent=2)

        return [TextContent(type="text", text=response_text)]

    async def get_favorites(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """
        Get favorite tools.

        Args:
            arguments: Tool arguments (none)

        Returns:
            Favorite tools as TextContent
        """
        import json

        tools = await self.tool_registry.get_favorites()

        favorites = [
            {
                "id": tool.id,
                "name": tool.name,
                "description": tool.description,
                "category": tool.category,
                "usage_count": tool.usage_count,
            }
            for tool in tools
        ]

        response_text = json.dumps({
            "count": len(favorites),
            "favorites": favorites,
        }, indent=2)

        return [TextContent(type="text", text=response_text)]
