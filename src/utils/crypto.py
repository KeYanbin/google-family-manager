"""
DPAPI Encryption Module
Windows Data Protection API wrapper for secure session storage
"""

import json
import base64
from pathlib import Path
from typing import Any, Optional
from datetime import datetime

# Windows-specific imports
try:
    import win32crypt
    DPAPI_AVAILABLE = True
except ImportError:
    DPAPI_AVAILABLE = False
    # Fallback for non-Windows platforms (development only)


class DPAPIError(Exception):
    """DPAPI operation error"""
    pass


class DPAPIManager:
    """
    Windows DPAPI encryption manager for secure local storage

    Uses Windows Data Protection API to encrypt sensitive data.
    Data encrypted with DPAPI can only be decrypted by the same
    Windows user on the same machine.
    """

    def __init__(self):
        """Initialize DPAPI manager"""
        if not DPAPI_AVAILABLE:
            raise DPAPIError(
                "DPAPI not available. This module requires Windows "
                "and the pywin32 package."
            )

    def encrypt(self, data: bytes, description: str = "") -> bytes:
        """
        Encrypt data using DPAPI

        Args:
            data: Raw bytes to encrypt
            description: Optional description for the encrypted blob

        Returns:
            Encrypted bytes

        Raises:
            DPAPIError: If encryption fails
        """
        try:
            encrypted = win32crypt.CryptProtectData(
                data,
                description,
                None,  # Optional entropy
                None,  # Reserved
                None,  # Prompt struct
                0      # Flags
            )
            return encrypted
        except Exception as e:
            raise DPAPIError(f"Encryption failed: {e}")

    def decrypt(self, encrypted_data: bytes) -> tuple[bytes, str]:
        """
        Decrypt DPAPI-encrypted data

        Args:
            encrypted_data: Encrypted bytes

        Returns:
            Tuple of (decrypted bytes, description)

        Raises:
            DPAPIError: If decryption fails
        """
        try:
            description, data = win32crypt.CryptUnprotectData(
                encrypted_data,
                None,  # Optional entropy
                None,  # Reserved
                None,  # Prompt struct
                0      # Flags
            )
            return data, description
        except Exception as e:
            raise DPAPIError(f"Decryption failed: {e}")

    def encrypt_string(self, text: str, description: str = "") -> str:
        """
        Encrypt a string and return base64-encoded result

        Args:
            text: String to encrypt
            description: Optional description

        Returns:
            Base64-encoded encrypted string
        """
        encrypted = self.encrypt(text.encode("utf-8"), description)
        return base64.b64encode(encrypted).decode("ascii")

    def decrypt_string(self, encrypted_text: str) -> str:
        """
        Decrypt a base64-encoded encrypted string

        Args:
            encrypted_text: Base64-encoded encrypted string

        Returns:
            Decrypted string
        """
        encrypted_bytes = base64.b64decode(encrypted_text)
        decrypted, _ = self.decrypt(encrypted_bytes)
        return decrypted.decode("utf-8")

    def encrypt_json(self, data: Any, description: str = "") -> str:
        """
        Encrypt a JSON-serializable object

        Args:
            data: JSON-serializable data
            description: Optional description

        Returns:
            Base64-encoded encrypted string
        """
        json_str = json.dumps(data, ensure_ascii=False)
        return self.encrypt_string(json_str, description)

    def decrypt_json(self, encrypted_text: str) -> Any:
        """
        Decrypt to a JSON object

        Args:
            encrypted_text: Base64-encoded encrypted string

        Returns:
            Decrypted JSON object
        """
        json_str = self.decrypt_string(encrypted_text)
        return json.loads(json_str)

    def save_encrypted_file(
        self,
        data: Any,
        file_path: Path,
        description: str = ""
    ) -> None:
        """
        Save encrypted data to a file

        Args:
            data: JSON-serializable data to save
            file_path: Path to save the encrypted file
            description: Optional description
        """
        # Add metadata
        wrapper = {
            "encrypted_at": datetime.now().isoformat(),
            "data": self.encrypt_json(data, description)
        }

        # Ensure directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(wrapper, f, indent=2)

    def load_encrypted_file(self, file_path: Path) -> Optional[Any]:
        """
        Load and decrypt data from a file

        Args:
            file_path: Path to the encrypted file

        Returns:
            Decrypted data, or None if file doesn't exist

        Raises:
            DPAPIError: If decryption fails
        """
        if not file_path.exists():
            return None

        with open(file_path, "r", encoding="utf-8") as f:
            wrapper = json.load(f)

        return self.decrypt_json(wrapper["data"])

    def get_encrypted_file_metadata(self, file_path: Path) -> Optional[dict]:
        """
        Get metadata from an encrypted file without decrypting

        Args:
            file_path: Path to the encrypted file

        Returns:
            Metadata dict with 'encrypted_at' timestamp, or None
        """
        if not file_path.exists():
            return None

        with open(file_path, "r", encoding="utf-8") as f:
            wrapper = json.load(f)

        return {
            "encrypted_at": wrapper.get("encrypted_at"),
            "file_size": file_path.stat().st_size
        }


# Singleton instance
_dpapi_manager: Optional[DPAPIManager] = None


def get_dpapi_manager() -> DPAPIManager:
    """Get the singleton DPAPI manager instance"""
    global _dpapi_manager
    if _dpapi_manager is None:
        _dpapi_manager = DPAPIManager()
    return _dpapi_manager


def is_dpapi_available() -> bool:
    """Check if DPAPI is available on this system"""
    return DPAPI_AVAILABLE
