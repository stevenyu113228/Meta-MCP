"""Configuration management for Meta-MCP."""

import json
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.storage.models import Settings
from src.utils.crypto import get_crypto_manager


class ConfigManager:
    """Manages application configuration and settings."""

    def __init__(self, session_factory):
        """
        Initialize config manager.

        Args:
            session_factory: Callable that returns AsyncSession context manager
        """
        self.session_factory = session_factory
        self.crypto = get_crypto_manager()

    async def get_setting(
        self, key: str, default: Optional[Any] = None, decrypt: bool = False
    ) -> Optional[Any]:
        """
        Get a setting value.

        Args:
            key: Setting key
            default: Default value if not found
            decrypt: Whether to decrypt the value

        Returns:
            Setting value (parsed from JSON) or default
        """
        async with self.session_factory() as session:
            result = await session.execute(select(Settings).where(Settings.key == key))
            setting = result.scalar_one_or_none()

            if setting is None:
                return default

            value = setting.value
            if setting.encrypted or decrypt:
                value = self.crypto.decrypt(value)

            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value

    async def set_setting(
        self, key: str, value: Any, encrypt: bool = False
    ) -> None:
        """
        Set a setting value.

        Args:
            key: Setting key
            value: Setting value (will be JSON serialized)
            encrypt: Whether to encrypt the value
        """
        async with self.session_factory() as session:
            # Serialize value to JSON
            json_value = json.dumps(value) if not isinstance(value, str) else value

            # Encrypt if requested
            if encrypt:
                json_value = self.crypto.encrypt(json_value)

            # Update or insert
            result = await session.execute(select(Settings).where(Settings.key == key))
            setting = result.scalar_one_or_none()

            if setting:
                setting.value = json_value
                setting.encrypted = encrypt
            else:
                setting = Settings(key=key, value=json_value, encrypted=encrypt)
                session.add(setting)

            await session.commit()

    async def delete_setting(self, key: str) -> bool:
        """
        Delete a setting.

        Args:
            key: Setting key

        Returns:
            True if setting was deleted, False if not found
        """
        async with self.session_factory() as session:
            result = await session.execute(select(Settings).where(Settings.key == key))
            setting = result.scalar_one_or_none()

            if setting:
                await session.delete(setting)
                await session.commit()
                return True
            return False

    async def get_openai_settings(self) -> Dict[str, Any]:
        """
        Get OpenAI API settings.

        Returns:
            Dictionary with api_endpoint, api_key, model, chat_model
        """
        return {
            "api_endpoint": await self.get_setting(
                "openai.api_endpoint", "https://api.openai.com/v1"
            ),
            "api_key": await self.get_setting("openai.api_key", "", decrypt=True),
            "model": await self.get_setting(
                "openai.model", "text-embedding-3-small"
            ),
            "chat_model": await self.get_setting(
                "openai.chat_model", "gpt-5"
            ),
        }

    async def set_openai_settings(
        self,
        api_endpoint: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ) -> None:
        """
        Set OpenAI API settings.

        Args:
            api_endpoint: OpenAI API endpoint URL
            api_key: OpenAI API key (will be encrypted)
            model: OpenAI embedding model name
        """
        if api_endpoint is not None:
            await self.set_setting("openai.api_endpoint", api_endpoint)
        if api_key is not None:
            await self.set_setting("openai.api_key", api_key, encrypt=True)
        if model is not None:
            await self.set_setting("openai.model", model)

    async def is_openai_configured(self) -> bool:
        """Check if OpenAI settings are configured."""
        settings = await self.get_openai_settings()
        return bool(settings.get("api_key"))

    async def get_openai_settings_masked(self) -> Dict[str, Any]:
        """
        Get OpenAI settings with masked API key.

        Returns:
            Dictionary with api_endpoint, api_key_masked, model, is_configured
        """
        settings = await self.get_openai_settings()
        api_key = settings.get("api_key", "")

        return {
            "api_endpoint": settings.get("api_endpoint"),
            "api_key_masked": self.crypto.mask_key(api_key) if api_key else "",
            "model": settings.get("model"),
            "is_configured": bool(api_key),
        }
