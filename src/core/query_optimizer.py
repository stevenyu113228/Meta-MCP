"""Query Optimizer using LLM to refine search queries for better tool discovery."""

import logging
from typing import List, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)


class QueryOptimizer:
    """
    Uses LLM to optimize and refine user search queries.

    This creates a two-stage search process:
    1. User LLM sends raw query to Meta-MCP
    2. Meta-MCP's internal LLM refines the query
    3. Refined query is used for embedding search
    """

    def __init__(self, config_manager):
        """
        Initialize Query Optimizer.

        Args:
            config_manager: ConfigManager instance for accessing OpenAI settings
        """
        self.config_manager = config_manager
        self.llm: Optional[ChatOpenAI] = None
        self._initialized = False

    async def initialize(self):
        """Initialize the LLM for query optimization."""
        try:
            settings = await self.config_manager.get_openai_settings()

            if not settings.get("api_key"):
                logger.warning("OpenAI API key not configured, query optimizer disabled")
                return

            self.llm = ChatOpenAI(
                openai_api_key=settings["api_key"],
                openai_api_base=settings["api_endpoint"],
                model=settings.get("chat_model", "gpt-5"),  # Use gpt-5 for query optimization
                temperature=0.3,  # Low temperature for consistent results
            )

            self._initialized = True
            logger.info("Query optimizer initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize query optimizer: {e}")
            self._initialized = False

    def is_ready(self) -> bool:
        """Check if query optimizer is ready."""
        return self._initialized and self.llm is not None

    async def optimize_query(self, user_query: str, max_keywords: int = 3) -> List[str]:
        """
        Optimize user query into effective search keywords.

        Args:
            user_query: Original query from user
            max_keywords: Maximum number of keywords to extract

        Returns:
            List of optimized keywords for embedding search
        """
        if not self.is_ready():
            # Fallback: return original query as single keyword
            logger.warning("Query optimizer not ready, using original query")
            return [user_query.strip()]

        try:
            system_prompt = """You are a search query optimizer for a tool discovery system.
Your task is to extract the MOST RELEVANT keywords from user queries for semantic search.

RULES:
1. Extract 1-3 SHORT, SPECIFIC keywords
2. Focus on tool names, actions, or technologies
3. Remove filler words, explanations, and context
4. Prioritize technical terms and tool names
5. Return keywords as a comma-separated list

EXAMPLES:

Input: "I need to scan a network to find open ports and vulnerabilities"
Output: nmap, port scan, vulnerability

Input: "help me test an API endpoint for security issues"
Output: api test, security, fuzzing

Input: "nmap network scan port scanning vulnerability detection"
Output: nmap, vulnerability scan

Input: "read file content"
Output: read file, filesystem

Input: "tools for scanning networks and finding open ports"
Output: network scan, port discovery"""

            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Extract {max_keywords} keywords from: {user_query}")
            ]

            response = await self.llm.ainvoke(messages)
            optimized = response.content.strip()

            # Parse comma-separated keywords
            keywords = [k.strip() for k in optimized.split(',')]
            keywords = [k for k in keywords if k][:max_keywords]

            logger.info(f"Query optimization: '{user_query}' → {keywords}")
            return keywords if keywords else [user_query.strip()]

        except Exception as e:
            logger.error(f"Query optimization failed: {e}")
            # Fallback to original query
            return [user_query.strip()]

    async def expand_query(self, keywords: List[str]) -> List[str]:
        """
        Expand keywords with synonyms and related terms.

        Args:
            keywords: List of keywords

        Returns:
            Expanded list including synonyms
        """
        if not self.is_ready():
            return keywords

        try:
            system_prompt = """You are a technical term expander for tool discovery.
Given keywords, provide relevant synonyms and related technical terms.

RULES:
1. Provide 2-3 alternative terms for each keyword
2. Include common abbreviations and full names
3. Include related technologies or tools
4. Keep terms technical and specific
5. Return as comma-separated list

EXAMPLES:

Input: nmap
Output: nmap, network scanner, port scanner, network mapping

Input: api test
Output: api test, api fuzzer, endpoint testing, http testing

Input: vulnerability scan
Output: vulnerability scan, security scan, vuln assessment, pentest"""

            keywords_str = ", ".join(keywords)
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Expand these keywords: {keywords_str}")
            ]

            response = await self.llm.ainvoke(messages)
            expanded = response.content.strip()

            # Parse expanded terms
            all_terms = [t.strip() for t in expanded.split(',')]
            all_terms = [t for t in all_terms if t]

            logger.info(f"Query expansion: {keywords} → {all_terms}")
            return all_terms

        except Exception as e:
            logger.error(f"Query expansion failed: {e}")
            return keywords
