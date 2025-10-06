"""Encryption utilities for sensitive data."""

import os
from typing import Optional

from cryptography.fernet import Fernet


class CryptoManager:
    """Manages encryption and decryption of sensitive data."""

    def __init__(self, key: Optional[bytes] = None):
        """
        Initialize crypto manager.

        Args:
            key: Encryption key. If None, generates or loads from environment.
        """
        if key is None:
            # Try to load from environment, otherwise generate new key
            key_str = os.getenv("META_MCP_ENCRYPTION_KEY")
            if key_str:
                self.key = key_str.encode()
            else:
                self.key = Fernet.generate_key()
                # In production, this should be saved securely
                print(
                    "WARNING: Generated new encryption key. "
                    "Set META_MCP_ENCRYPTION_KEY environment variable to persist this key:"
                )
                print(f"META_MCP_ENCRYPTION_KEY={self.key.decode()}")
        else:
            self.key = key

        self.fernet = Fernet(self.key)

    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt plaintext string.

        Args:
            plaintext: String to encrypt

        Returns:
            Encrypted string (base64 encoded)
        """
        if not plaintext:
            return ""
        encrypted_bytes = self.fernet.encrypt(plaintext.encode())
        return encrypted_bytes.decode()

    def decrypt(self, encrypted: str) -> str:
        """
        Decrypt encrypted string.

        Args:
            encrypted: Encrypted string (base64 encoded)

        Returns:
            Decrypted plaintext string
        """
        if not encrypted:
            return ""
        decrypted_bytes = self.fernet.decrypt(encrypted.encode())
        return decrypted_bytes.decode()

    @staticmethod
    def generate_key() -> str:
        """
        Generate a new encryption key.

        Returns:
            Base64 encoded encryption key
        """
        return Fernet.generate_key().decode()

    def mask_key(self, key: str, show_chars: int = 4) -> str:
        """
        Mask API key or sensitive string.

        Args:
            key: Key to mask
            show_chars: Number of characters to show at start and end

        Returns:
            Masked key (e.g., "sk-...abc123")
        """
        if not key or len(key) <= show_chars * 2:
            return "*" * len(key) if key else ""

        prefix = key[:show_chars]
        suffix = key[-show_chars:]
        return f"{prefix}...{suffix}"


# Global instance
_crypto_manager: Optional[CryptoManager] = None


def get_crypto_manager() -> CryptoManager:
    """Get global crypto manager instance."""
    global _crypto_manager
    if _crypto_manager is None:
        _crypto_manager = CryptoManager()
    return _crypto_manager
