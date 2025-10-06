"""Tests for configuration manager."""

import pytest

from src.utils.crypto import CryptoManager


@pytest.mark.asyncio
async def test_set_and_get_setting(config_manager):
    """Test setting and getting a simple setting."""
    await config_manager.set_setting("test.key", "test value")
    value = await config_manager.get_setting("test.key")
    assert value == "test value"


@pytest.mark.asyncio
async def test_set_and_get_encrypted_setting(config_manager):
    """Test setting and getting an encrypted setting."""
    secret = "my-secret-key"
    await config_manager.set_setting("test.secret", secret, encrypt=True)

    # Get with decrypt
    value = await config_manager.get_setting("test.secret", decrypt=True)
    assert value == secret


@pytest.mark.asyncio
async def test_set_and_get_json_setting(config_manager):
    """Test setting and getting a JSON value."""
    data = {"key": "value", "number": 42, "list": [1, 2, 3]}
    await config_manager.set_setting("test.json", data)

    value = await config_manager.get_setting("test.json")
    assert value == data


@pytest.mark.asyncio
async def test_update_setting(config_manager):
    """Test updating an existing setting."""
    await config_manager.set_setting("test.key", "original")
    await config_manager.set_setting("test.key", "updated")

    value = await config_manager.get_setting("test.key")
    assert value == "updated"


@pytest.mark.asyncio
async def test_delete_setting(config_manager):
    """Test deleting a setting."""
    await config_manager.set_setting("test.key", "value")

    deleted = await config_manager.delete_setting("test.key")
    assert deleted is True

    value = await config_manager.get_setting("test.key", default="default")
    assert value == "default"


@pytest.mark.asyncio
async def test_delete_nonexistent_setting(config_manager):
    """Test deleting a setting that doesn't exist."""
    deleted = await config_manager.delete_setting("nonexistent.key")
    assert deleted is False


@pytest.mark.asyncio
async def test_openai_settings(config_manager):
    """Test OpenAI settings management."""
    # Set OpenAI settings
    await config_manager.set_openai_settings(
        api_endpoint="https://api.openai.com/v1",
        api_key="sk-test-key-123",
        model="text-embedding-3-small",
    )

    # Get settings
    settings = await config_manager.get_openai_settings()
    assert settings["api_endpoint"] == "https://api.openai.com/v1"
    assert settings["api_key"] == "sk-test-key-123"
    assert settings["model"] == "text-embedding-3-small"

    # Check if configured
    is_configured = await config_manager.is_openai_configured()
    assert is_configured is True


@pytest.mark.asyncio
async def test_openai_settings_masked(config_manager):
    """Test getting OpenAI settings with masked API key."""
    await config_manager.set_openai_settings(
        api_key="sk-1234567890abcdef",
    )

    settings = await config_manager.get_openai_settings_masked()
    assert settings["api_key_masked"] == "sk-1...cdef"
    assert settings["is_configured"] is True


@pytest.mark.asyncio
async def test_openai_not_configured(config_manager):
    """Test OpenAI not configured state."""
    is_configured = await config_manager.is_openai_configured()
    assert is_configured is False

    settings = await config_manager.get_openai_settings_masked()
    assert settings["api_key_masked"] == ""
    assert settings["is_configured"] is False


def test_crypto_encrypt_decrypt():
    """Test encryption and decryption."""
    crypto = CryptoManager()

    plaintext = "my secret data"
    encrypted = crypto.encrypt(plaintext)

    # Encrypted should be different from plaintext
    assert encrypted != plaintext

    # Decrypt should return original
    decrypted = crypto.decrypt(encrypted)
    assert decrypted == plaintext


def test_crypto_mask_key():
    """Test API key masking."""
    crypto = CryptoManager()

    key = "sk-1234567890abcdef"
    masked = crypto.mask_key(key, show_chars=4)
    assert masked == "sk-1...cdef"

    # Short keys
    short_key = "abc"
    masked_short = crypto.mask_key(short_key)
    assert masked_short == "***"


def test_crypto_generate_key():
    """Test key generation."""
    key1 = CryptoManager.generate_key()
    key2 = CryptoManager.generate_key()

    # Keys should be different
    assert key1 != key2

    # Keys should be valid base64
    assert len(key1) > 0
    assert isinstance(key1, str)
