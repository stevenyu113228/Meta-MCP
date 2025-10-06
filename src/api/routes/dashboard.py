"""
Dashboard statistics API routes
"""
from fastapi import APIRouter, Request
from sqlalchemy import select, func
from src.storage.database import Database
from src.storage.models import MCPServer, Tool, ExecutionLog

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats")
async def get_stats(request: Request):
    """Get dashboard statistics"""
    db: Database = request.app.state.db
    async with db.get_session() as session:
        # Count servers
        servers_result = await session.execute(
            select(
                func.count(MCPServer.id).label("total"),
                func.count(MCPServer.id).filter(MCPServer.status == "running").label("active")
            )
        )
        servers_stats = servers_result.one()

        # Count tools
        tools_result = await session.execute(
            select(
                func.count(Tool.id).label("total"),
                func.count(Tool.id).filter(Tool.is_favorite == True).label("favorites")
            )
        )
        tools_stats = tools_result.one()

        # Count executions
        executions_result = await session.execute(
            select(func.count(ExecutionLog.id))
        )
        total_executions = executions_result.scalar() or 0

        return {
            "total_servers": servers_stats.total or 0,
            "active_servers": servers_stats.active or 0,
            "total_tools": tools_stats.total or 0,
            "favorite_tools": tools_stats.favorites or 0,
            "total_executions": total_executions
        }
