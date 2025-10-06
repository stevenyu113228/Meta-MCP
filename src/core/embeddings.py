"""Embedding Service using LangChain and Chroma for semantic tool search."""

import logging
from typing import List, Dict, Any, Optional

from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain.schema import Document

from src.mcp_server.config import ConfigManager

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for embedding and semantic search of tools."""

    def __init__(self, config_manager: ConfigManager, persist_directory: str = "./data/vectorstore"):
        """
        Initialize Embedding Service.

        Args:
            config_manager: Configuration manager for OpenAI settings
            persist_directory: Directory to persist vector store
        """
        self.config_manager = config_manager
        self.persist_directory = persist_directory
        self.embeddings: Optional[OpenAIEmbeddings] = None
        self.vectorstore: Optional[Chroma] = None

    async def initialize(self) -> bool:
        """
        Initialize embedding service with OpenAI settings.

        Returns:
            True if initialization successful, False otherwise
        """
        try:
            # Get OpenAI settings
            settings = await self.config_manager.get_openai_settings()

            if not settings.get("api_key"):
                logger.warning("OpenAI API key not configured")
                return False

            # Initialize OpenAI Embeddings
            self.embeddings = OpenAIEmbeddings(
                openai_api_key=settings["api_key"],
                openai_api_base=settings["api_endpoint"],
                model=settings["model"],
            )

            # Initialize Chroma vector store
            self.vectorstore = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self.embeddings,
                collection_name="mcp_tools",
            )

            logger.info("Embedding service initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize embedding service: {e}")
            return False

    def is_initialized(self) -> bool:
        """Check if service is initialized."""
        return self.embeddings is not None and self.vectorstore is not None

    async def add_tool(
        self,
        tool_id: str,
        name: str,
        description: str,
        category: Optional[str] = None,
    ) -> bool:
        """
        Add a tool to the vector store.

        Args:
            tool_id: Unique tool identifier
            name: Tool name
            description: Tool description
            category: Tool category

        Returns:
            True if added successfully
        """
        if not self.is_initialized():
            await self.initialize()

        if not self.is_initialized():
            logger.error("Cannot add tool: embedding service not initialized")
            return False

        try:
            # Create searchable text combining name and description
            text = f"{name}: {description}"
            if category:
                text += f" (Category: {category})"

            # Create document
            doc = Document(
                page_content=text,
                metadata={
                    "tool_id": tool_id,
                    "name": name,
                    "category": category or "general",
                }
            )

            # Add to vector store
            self.vectorstore.add_documents([doc], ids=[tool_id])

            logger.debug(f"Added tool to vector store: {tool_id}")
            return True

        except Exception as e:
            logger.error(f"Error adding tool {tool_id} to vector store: {e}")
            return False

    async def add_tools_batch(self, tools: List[Dict[str, Any]]) -> int:
        """
        Add multiple tools to vector store.

        Args:
            tools: List of tool dictionaries with id, name, description, category

        Returns:
            Number of tools added successfully
        """
        added_count = 0
        for tool in tools:
            success = await self.add_tool(
                tool_id=tool["id"],
                name=tool["name"],
                description=tool.get("description", ""),
                category=tool.get("category"),
            )
            if success:
                added_count += 1

        return added_count

    async def search_tools(
        self,
        query: str,
        limit: int = 5,
        filter_category: Optional[str] = None,
    ) -> List[str]:
        """
        Search for tools using semantic similarity.

        Args:
            query: Search query
            limit: Maximum number of results
            filter_category: Optional category filter

        Returns:
            List of tool IDs ranked by relevance
        """
        if not self.is_initialized():
            await self.initialize()

        if not self.is_initialized():
            logger.error("Cannot search: embedding service not initialized")
            return []

        try:
            # Build filter if category specified
            search_kwargs = {"k": limit}
            if filter_category:
                search_kwargs["filter"] = {"category": filter_category}

            # Perform semantic search
            results = self.vectorstore.similarity_search(
                query,
                k=limit,
                **search_kwargs
            )

            # Extract tool IDs
            tool_ids = [doc.metadata["tool_id"] for doc in results]

            logger.debug(f"Search query '{query}' returned {len(tool_ids)} results")
            return tool_ids

        except Exception as e:
            logger.error(f"Error searching tools: {e}")
            return []

    async def remove_tool(self, tool_id: str) -> bool:
        """
        Remove a tool from vector store.

        Args:
            tool_id: Tool identifier

        Returns:
            True if removed successfully
        """
        if not self.is_initialized():
            return False

        try:
            self.vectorstore.delete(ids=[tool_id])
            logger.debug(f"Removed tool from vector store: {tool_id}")
            return True

        except Exception as e:
            logger.error(f"Error removing tool {tool_id}: {e}")
            return False

    async def remove_tools_by_server(self, server_id: str, tool_ids: List[str]) -> int:
        """
        Remove all tools for a specific server.

        Args:
            server_id: MCP server identifier
            tool_ids: List of tool IDs to remove

        Returns:
            Number of tools removed
        """
        removed_count = 0
        for tool_id in tool_ids:
            if await self.remove_tool(tool_id):
                removed_count += 1

        return removed_count

    async def rebuild_index(self, tools: List[Dict[str, Any]]) -> int:
        """
        Rebuild the entire vector store index.

        Args:
            tools: List of all tools to index

        Returns:
            Number of tools indexed
        """
        if not self.is_initialized():
            await self.initialize()

        if not self.is_initialized():
            logger.error("Cannot rebuild index: embedding service not initialized")
            return 0

        try:
            # Clear existing collection
            # Note: Chroma doesn't have a direct clear method, so we recreate
            self.vectorstore = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self.embeddings,
                collection_name="mcp_tools",
            )

            # Add all tools
            indexed_count = await self.add_tools_batch(tools)

            logger.info(f"Rebuilt vector store index with {indexed_count} tools")
            return indexed_count

        except Exception as e:
            logger.error(f"Error rebuilding index: {e}")
            return 0

    def get_stats(self) -> Dict[str, Any]:
        """
        Get vector store statistics.

        Returns:
            Dictionary with stats
        """
        if not self.is_initialized():
            return {"initialized": False}

        try:
            collection = self.vectorstore._collection
            count = collection.count()

            return {
                "initialized": True,
                "tool_count": count,
                "collection_name": "mcp_tools",
                "persist_directory": self.persist_directory,
            }
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {"initialized": True, "error": str(e)}
