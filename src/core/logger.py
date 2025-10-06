"""Structured logging system for Meta-MCP."""

import json
import logging
import sys
from datetime import datetime
from typing import Any, Dict, Optional
import uuid

import structlog

# Configure structlog
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)


def get_logger(name: str = "meta-mcp") -> structlog.BoundLogger:
    """
    Get a structured logger instance.

    Args:
        name: Logger name

    Returns:
        Structured logger
    """
    return structlog.get_logger(name)


class ExecutionLogger:
    """Logger for tool execution tracking."""

    def __init__(self, session_factory):
        """
        Initialize execution logger.

        Args:
            session_factory: Callable that returns AsyncSession context manager
        """
        self.session_factory = session_factory
        self.logger = get_logger("execution")

    async def log_execution(
        self,
        tool_id: str,
        mcp_server_id: str,
        parameters: Dict[str, Any],
        result: Optional[Any] = None,
        error_message: Optional[str] = None,
        execution_time_ms: int = 0,
    ) -> str:
        """
        Log a tool execution to the database.

        Args:
            tool_id: Tool identifier
            mcp_server_id: MCP server identifier
            parameters: Tool parameters
            result: Execution result
            error_message: Error message if failed
            execution_time_ms: Execution time in milliseconds

        Returns:
            Log ID
        """
        from src.storage.models import ExecutionLog

        log_id = str(uuid.uuid4())
        status = "success" if error_message is None else "error"

        async with self.session_factory() as session:
            log = ExecutionLog(
                id=log_id,
                tool_id=tool_id,
                mcp_server_id=mcp_server_id,
                parameters=json.dumps(parameters),
                result=json.dumps(result) if result is not None else None,
                status=status,
                error_message=error_message,
                execution_time_ms=execution_time_ms,
            )

            session.add(log)
            await session.commit()

        # Also log to structured logger
        self.logger.info(
            "tool_execution",
            log_id=log_id,
            tool_id=tool_id,
            mcp_server_id=mcp_server_id,
            status=status,
            execution_time_ms=execution_time_ms,
            error=error_message,
        )

        return log_id

    async def get_recent_logs(
        self,
        limit: int = 100,
        tool_id: Optional[str] = None,
        mcp_server_id: Optional[str] = None,
        status: Optional[str] = None,
    ) -> list:
        """
        Get recent execution logs.

        Args:
            limit: Maximum number of logs
            tool_id: Filter by tool
            mcp_server_id: Filter by server
            status: Filter by status

        Returns:
            List of execution logs
        """
        from sqlalchemy import select
        from src.storage.models import ExecutionLog

        async with self.session_factory() as session:
            query = select(ExecutionLog).order_by(ExecutionLog.created_at.desc())

            if tool_id:
                query = query.where(ExecutionLog.tool_id == tool_id)

            if mcp_server_id:
                query = query.where(ExecutionLog.mcp_server_id == mcp_server_id)

            if status:
                query = query.where(ExecutionLog.status == status)

            query = query.limit(limit)

            result = await session.execute(query)
            return list(result.scalars().all())


# Global logger instance
logger = get_logger()
