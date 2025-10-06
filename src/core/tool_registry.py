"""Tool Registry for managing tool metadata and search."""

import json
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any

from sqlalchemy import select, update, delete, or_
from sqlalchemy.ext.asyncio import AsyncSession

from src.storage.models import Tool, MCPServer

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Manages tool registration, storage, and retrieval."""

    def __init__(self, session_factory):
        """
        Initialize Tool Registry.

        Args:
            session_factory: Callable that returns AsyncSession context manager
        """
        self.session_factory = session_factory

    async def register_tools(
        self,
        server_id: str,
        tools: List[Dict[str, Any]],
    ) -> int:
        """
        Register tools from an MCP server.

        Args:
            server_id: MCP server identifier
            tools: List of tool definitions from MCP server

        Returns:
            Number of tools registered
        """
        async with self.session_factory() as session:
            # Verify server exists
            result = await session.execute(
                select(MCPServer).where(MCPServer.id == server_id)
            )
            server = result.scalar_one_or_none()
            if not server:
                raise ValueError(f"Server {server_id} not found")

            # Delete existing tools for this server
            await session.execute(
                delete(Tool).where(Tool.mcp_server_id == server_id)
            )

            # Register new tools
            registered_count = 0
            for tool_def in tools:
                tool_id = f"{server_id}_{tool_def['name']}"

                # Extract category from description or tags
                category = self._extract_category(tool_def)

                # Create tool record
                tool = Tool(
                    id=tool_id,
                    mcp_server_id=server_id,
                    name=tool_def["name"],
                    description=tool_def.get("description", ""),
                    category=category,
                    tags=json.dumps([]),  # Can be enhanced later
                    schema=json.dumps(tool_def.get("inputSchema", {})),
                    is_favorite=False,
                    usage_count=0,
                )

                session.add(tool)
                registered_count += 1

            await session.commit()
            logger.info(f"Registered {registered_count} tools for server {server_id}")
            return registered_count

    def _extract_category(self, tool_def: Dict[str, Any]) -> Optional[str]:
        """
        Extract category from tool definition.

        Args:
            tool_def: Tool definition

        Returns:
            Category name or None
        """
        # Simple category extraction based on tool name
        name = tool_def.get("name", "").lower()

        if "file" in name or "read" in name or "write" in name or "list" in name:
            return "filesystem"
        elif "search" in name or "query" in name or "find" in name:
            return "search"
        elif "db" in name or "database" in name or "sql" in name:
            return "database"
        elif "http" in name or "request" in name or "api" in name:
            return "network"
        elif "git" in name:
            return "version_control"

        return "general"

    async def get_tool(self, tool_id: str) -> Optional[Tool]:
        """
        Get a specific tool by ID.

        Args:
            tool_id: Tool identifier

        Returns:
            Tool model or None
        """
        async with self.session_factory() as session:
            result = await session.execute(
                select(Tool).where(Tool.id == tool_id)
            )
            return result.scalar_one_or_none()

    async def list_tools(
        self,
        server_id: Optional[str] = None,
        category: Optional[str] = None,
        favorites_only: bool = False,
    ) -> List[Tool]:
        """
        List tools with optional filtering.

        Args:
            server_id: Filter by MCP server
            category: Filter by category
            favorites_only: Only return favorite tools

        Returns:
            List of Tool models
        """
        async with self.session_factory() as session:
            query = select(Tool)

            if server_id:
                query = query.where(Tool.mcp_server_id == server_id)

            if category:
                query = query.where(Tool.category == category)

            if favorites_only:
                query = query.where(Tool.is_favorite == True)

            # Order by usage count and name
            query = query.order_by(Tool.usage_count.desc(), Tool.name)

            result = await session.execute(query)
            return list(result.scalars().all())

    async def search_tools(
        self,
        query: str,
        limit: int = 10,
    ) -> List[Tool]:
        """
        Search tools by keyword (simple text search).

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of matching Tool models
        """
        async with self.session_factory() as session:
            search_pattern = f"%{query}%"

            stmt = (
                select(Tool)
                .where(
                    or_(
                        Tool.name.ilike(search_pattern),
                        Tool.description.ilike(search_pattern),
                        Tool.category.ilike(search_pattern),
                    )
                )
                .order_by(Tool.usage_count.desc())
                .limit(limit)
            )

            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def mark_favorite(self, tool_id: str, is_favorite: bool) -> bool:
        """
        Mark or unmark a tool as favorite.

        Args:
            tool_id: Tool identifier
            is_favorite: True to mark as favorite, False to unmark

        Returns:
            True if successful, False if tool not found
        """
        async with self.session_factory() as session:
            result = await session.execute(
                update(Tool)
                .where(Tool.id == tool_id)
                .values(is_favorite=is_favorite)
            )

            await session.commit()
            return result.rowcount > 0

    async def increment_usage(self, tool_id: str) -> bool:
        """
        Increment usage count for a tool.

        Args:
            tool_id: Tool identifier

        Returns:
            True if successful, False if tool not found
        """
        async with self.session_factory() as session:
            result = await session.execute(
                update(Tool)
                .where(Tool.id == tool_id)
                .values(
                    usage_count=Tool.usage_count + 1,
                    last_used_at=datetime.utcnow(),
                )
            )

            await session.commit()
            return result.rowcount > 0

    async def get_categories(self) -> List[str]:
        """
        Get all unique tool categories.

        Returns:
            List of category names
        """
        async with self.session_factory() as session:
            result = await session.execute(
                select(Tool.category).distinct().where(Tool.category != None)
            )
            return [row[0] for row in result.all()]

    async def get_favorites(self) -> List[Tool]:
        """
        Get all favorite tools.

        Returns:
            List of favorite Tool models
        """
        return await self.list_tools(favorites_only=True)

    async def get_tool_count(self, server_id: Optional[str] = None) -> int:
        """
        Get count of tools.

        Args:
            server_id: Optional server filter

        Returns:
            Number of tools
        """
        async with self.session_factory() as session:
            query = select(Tool)

            if server_id:
                query = query.where(Tool.mcp_server_id == server_id)

            result = await session.execute(query)
            return len(list(result.scalars().all()))

    async def delete_tools_by_server(self, server_id: str) -> int:
        """
        Delete all tools for a specific server.

        Args:
            server_id: MCP server identifier

        Returns:
            Number of tools deleted
        """
        async with self.session_factory() as session:
            result = await session.execute(
                delete(Tool).where(Tool.mcp_server_id == server_id)
            )
            await session.commit()
            return result.rowcount
