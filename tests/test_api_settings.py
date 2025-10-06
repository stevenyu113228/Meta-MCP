"""Tests for Settings API endpoints."""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch, AsyncMock

from src.api.main import app
from src.storage.database import Database


@pytest_asyncio.fixture
async def test_app():
    """Create test app with initialized database."""
    # Initialize database
    db = Database("sqlite+aiosqlite:///:memory:", echo=False)
    await db.init_db()

    # Set app state
    app.state.db = db

    yield app

    # Cleanup
    await db.close()


@pytest.mark.asyncio
async def test_get_openai_settings_not_configured(test_app):
    """Test getting OpenAI settings when not configured."""
    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        response = await client.get("/api/settings/openai")

    assert response.status_code == 200
    data = response.json()
    assert data["is_configured"] is False
    assert data["api_key_masked"] == ""


@pytest.mark.asyncio
async def test_update_openai_settings(test_app):
    """Test updating OpenAI settings."""
    settings_data = {
        "api_endpoint": "https://api.openai.com/v1",
        "api_key": "sk-test-key-123",
        "model": "text-embedding-3-small",
    }

    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        response = await client.put("/api/settings/openai", json=settings_data)

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True


@pytest.mark.asyncio
async def test_get_openai_settings_after_update(test_app):
    """Test getting OpenAI settings after updating."""
    # First, update settings
    settings_data = {
        "api_endpoint": "https://api.openai.com/v1",
        "api_key": "sk-1234567890abcdef",
        "model": "text-embedding-3-large",
    }

    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        await client.put("/api/settings/openai", json=settings_data)

        # Then get settings
        response = await client.get("/api/settings/openai")

    assert response.status_code == 200
    data = response.json()
    assert data["is_configured"] is True
    assert data["api_endpoint"] == "https://api.openai.com/v1"
    assert data["api_key_masked"] == "sk-1...cdef"  # Should be masked
    assert data["model"] == "text-embedding-3-large"


@pytest.mark.asyncio
async def test_test_openai_connection_not_configured(test_app):
    """Test connection when OpenAI is not configured."""
    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        response = await client.post("/api/settings/openai/test")

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is False
    assert "not configured" in data["message"].lower()


@pytest.mark.asyncio
async def test_test_openai_connection_success(test_app):
    """Test successful OpenAI connection (mocked)."""
    # First configure settings
    settings_data = {
        "api_endpoint": "https://api.openai.com/v1",
        "api_key": "sk-test-key",
        "model": "text-embedding-3-small",
    }

    # Mock OpenAI embeddings
    mock_embedding = [0.1] * 1536  # Typical embedding size

    with patch("langchain_openai.OpenAIEmbeddings") as mock_embeddings_class:
        mock_instance = AsyncMock()
        mock_instance.aembed_query = AsyncMock(return_value=mock_embedding)
        mock_embeddings_class.return_value = mock_instance

        async with AsyncClient(
            transport=ASGITransport(app=test_app), base_url="http://test"
        ) as client:
            # Update settings
            await client.put("/api/settings/openai", json=settings_data)

            # Test connection
            response = await client.post("/api/settings/openai/test")

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["model"] == "text-embedding-3-small"
    assert data["dimensions"] == 1536


@pytest.mark.asyncio
async def test_health_endpoint(test_app):
    """Test health check endpoint."""
    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_root_endpoint(test_app):
    """Test root endpoint."""
    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        response = await client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data
