"""
Execution logs API routes
"""
from typing import Optional
from fastapi import APIRouter, Request, Query
from sqlalchemy import select, desc
from src.storage.database import Database
from src.storage.models import ExecutionLog

router = APIRouter(prefix="/logs", tags=["logs"])


@router.get("")
async def list_logs(
    request: Request,
    mcp_server_id: Optional[str] = Query(None),
    tool_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0)
):
    """List execution logs with optional filters"""
    db: Database = request.app.state.db
    async with db.get_session() as session:
        query = select(ExecutionLog).order_by(desc(ExecutionLog.created_at))

        # Apply filters
        if mcp_server_id:
            query = query.filter(ExecutionLog.mcp_server_id == mcp_server_id)
        if tool_id:
            query = query.filter(ExecutionLog.tool_id == tool_id)
        if status:
            query = query.filter(ExecutionLog.status == status)

        # Apply pagination
        query = query.offset(offset).limit(limit)

        result = await session.execute(query)
        logs = result.scalars().all()

        return {
            "logs": [
                {
                    "id": log.id,
                    "tool_id": log.tool_id,
                    "tool_name": log.tool_id.split("_", 1)[-1] if "_" in log.tool_id else log.tool_id,
                    "mcp_server_id": log.mcp_server_id,
                    "mcp_server_name": log.mcp_server_id,  # Could join with MCPServer table for actual name
                    "parameters": log.parameters,
                    "result": log.result,
                    "status": log.status,
                    "error_message": log.error_message,
                    "execution_time_ms": log.execution_time_ms,
                    "created_at": log.created_at.isoformat() if log.created_at else None
                }
                for log in logs
            ],
            "total": len(logs),
            "offset": offset,
            "limit": limit
        }
