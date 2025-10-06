"""SQLAlchemy database models for Meta-MCP."""

from datetime import datetime
from typing import Optional

from sqlalchemy import String, Text, Boolean, Integer, DateTime, func, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class Settings(Base):
    """Settings storage with encryption support for sensitive data."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)  # JSON string
    encrypted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    def __repr__(self) -> str:
        return f"<Settings(key={self.key}, encrypted={self.encrypted})>"


class MCPServer(Base):
    """MCP Server configuration and status."""

    __tablename__ = "mcp_servers"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    command: Mapped[str] = mapped_column(String(255), nullable=False)
    args: Mapped[str] = mapped_column(Text, nullable=False)  # JSON list
    env: Mapped[str] = mapped_column(Text, nullable=False, default='{}')  # JSON dict
    status: Mapped[str] = mapped_column(String(20), nullable=False, default='stopped')  # running, stopped, error
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    last_health_check: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Relationships
    tools: Mapped[list["Tool"]] = relationship("Tool", back_populates="mcp_server", cascade="all, delete-orphan")
    execution_logs: Mapped[list["ExecutionLog"]] = relationship("ExecutionLog", back_populates="mcp_server", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<MCPServer(id={self.id}, name={self.name}, status={self.status})>"


class Tool(Base):
    """Tool metadata and schema."""

    __tablename__ = "tools"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)  # {server_id}_{tool_name}
    mcp_server_id: Mapped[str] = mapped_column(ForeignKey("mcp_servers.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    tags: Mapped[str] = mapped_column(Text, nullable=False, default='[]')  # JSON list
    schema: Mapped[str] = mapped_column(Text, nullable=False)  # JSON schema
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    usage_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)

    # Relationships
    mcp_server: Mapped["MCPServer"] = relationship("MCPServer", back_populates="tools")
    execution_logs: Mapped[list["ExecutionLog"]] = relationship("ExecutionLog", back_populates="tool", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Tool(id={self.id}, name={self.name}, category={self.category})>"


class ExecutionLog(Base):
    """Tool execution logs for tracking and debugging."""

    __tablename__ = "execution_logs"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    tool_id: Mapped[str] = mapped_column(ForeignKey("tools.id"), nullable=False, index=True)
    mcp_server_id: Mapped[str] = mapped_column(ForeignKey("mcp_servers.id"), nullable=False, index=True)
    parameters: Mapped[str] = mapped_column(Text, nullable=False)  # JSON
    result: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # success, error
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    execution_time_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False, index=True)

    # Relationships
    tool: Mapped["Tool"] = relationship("Tool", back_populates="execution_logs")
    mcp_server: Mapped["MCPServer"] = relationship("MCPServer", back_populates="execution_logs")

    def __repr__(self) -> str:
        return f"<ExecutionLog(id={self.id}, tool_id={self.tool_id}, status={self.status})>"
