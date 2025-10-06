"""Pytest configuration and fixtures."""

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from src.storage.database import Database
from src.mcp_server.config import ConfigManager


@pytest_asyncio.fixture
async def db():
    """Create test database."""
    database = Database("sqlite+aiosqlite:///:memory:", echo=False)
    await database.init_db()
    yield database
    await database.close()


@pytest_asyncio.fixture
async def session(db):
    """Create test database session."""
    async with db.get_session() as session:
        yield session


@pytest_asyncio.fixture
async def config_manager(db):
    """Create config manager for testing."""
    return ConfigManager(db.get_session)
