"""Settings API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from src.mcp_server.config import ConfigManager
from src.storage.database import Database


router = APIRouter()


# Pydantic models
class OpenAISettings(BaseModel):
    """OpenAI API settings request model."""

    api_endpoint: str = Field(
        default="https://api.openai.com/v1",
        description="OpenAI API endpoint URL",
    )
    api_key: str = Field(..., description="OpenAI API key")
    model: str = Field(
        default="text-embedding-3-small",
        description="OpenAI embedding model",
    )


class OpenAISettingsResponse(BaseModel):
    """OpenAI API settings response model."""

    api_endpoint: str
    api_key_masked: str = Field(description="Masked API key (e.g., sk-...abc123)")
    model: str
    is_configured: bool


class TestConnectionResponse(BaseModel):
    """Test connection response model."""

    success: bool
    message: str
    model: str = ""
    dimensions: int = 0


# Dependency injection
def get_db():
    """Get database from app state."""
    from src.api.main import get_db as _get_db
    return _get_db()


async def get_config_manager(db: Annotated[Database, Depends(get_db)]) -> ConfigManager:
    """Get config manager instance."""
    return ConfigManager(db.get_session)


@router.get("/settings/openai", response_model=OpenAISettingsResponse)
async def get_openai_settings(
    config: Annotated[ConfigManager, Depends(get_config_manager)]
) -> OpenAISettingsResponse:
    """Get OpenAI API settings (with masked API key)."""
    settings = await config.get_openai_settings_masked()
    return OpenAISettingsResponse(**settings)


@router.put("/settings/openai")
async def update_openai_settings(
    settings: OpenAISettings,
    config: Annotated[ConfigManager, Depends(get_config_manager)],
) -> dict:
    """Update OpenAI API settings."""
    try:
        await config.set_openai_settings(
            api_endpoint=settings.api_endpoint,
            api_key=settings.api_key,
            model=settings.model,
        )
        return {"success": True, "message": "OpenAI settings updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/settings/openai/test", response_model=TestConnectionResponse)
async def test_openai_connection(
    settings: OpenAISettings,
    config: Annotated[ConfigManager, Depends(get_config_manager)]
) -> TestConnectionResponse:
    """Test OpenAI API connection with provided settings."""
    try:
        from langchain_openai import OpenAIEmbeddings

        if not settings.api_key:
            return TestConnectionResponse(
                success=False,
                message="OpenAI API key not configured",
            )

        # Test connection by embedding a simple text
        embeddings = OpenAIEmbeddings(
            openai_api_key=settings.api_key,
            openai_api_base=settings.api_endpoint,
            model=settings.model,
        )

        test_embedding = await embeddings.aembed_query("test")

        return TestConnectionResponse(
            success=True,
            message="Connection successful",
            model=settings.model,
            dimensions=len(test_embedding),
        )

    except Exception as e:
        return TestConnectionResponse(
            success=False,
            message=f"Connection failed: {str(e)}",
        )
