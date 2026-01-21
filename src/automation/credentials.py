"""
Credentials Manager Module
Secure storage and management of login credentials

使用 Windows DPAPI 加密存储凭证
"""

import json
import hashlib
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass, asdict
from datetime import datetime

import pyotp

from ..utils.config import Config
from ..utils.logger import get_logger
from ..utils.crypto import DPAPIManager, is_dpapi_available

logger = get_logger(__name__)


@dataclass
class CredentialSummary:
    """Credential summary (without sensitive information)"""
    email: str
    has_totp: bool
    created_at: Optional[datetime] = None
    last_used: Optional[datetime] = None


@dataclass
class Credential:
    """Login credential for a Google account"""
    email: str
    password: str
    totp_secret: Optional[str] = None  # Base32 encoded TOTP secret
    created_at: Optional[datetime] = None
    last_used: Optional[datetime] = None

    def get_totp_code(self) -> Optional[str]:
        """
        Generate current TOTP code

        Returns:
            6-digit TOTP code, or None if no secret configured
        """
        if not self.totp_secret:
            return None

        try:
            # Clean up secret (remove spaces, uppercase)
            secret = self.totp_secret.replace(" ", "").upper()
            totp = pyotp.TOTP(secret)
            return totp.now()
        except Exception as e:
            logger.error(f"Failed to generate TOTP: {e}")
            return None

    def has_totp(self) -> bool:
        """Check if TOTP is configured"""
        return bool(self.totp_secret)


class CredentialsManager:
    """
    Secure credentials storage manager

    Features:
    - DPAPI encryption for Windows
    - One credential per email
    - TOTP code generation
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize credentials manager

        Args:
            config: Application configuration
        """
        self.config = config or Config.get_instance()

        # Credentials storage directory
        self._creds_dir = Path(self.config.session.storage_dir) / "credentials"
        self._creds_dir.mkdir(parents=True, exist_ok=True)

        # DPAPI manager for encryption
        self._dpapi: Optional[DPAPIManager] = None
        if is_dpapi_available():
            self._dpapi = DPAPIManager()
        else:
            logger.warning("DPAPI not available, credentials will be stored in plain text")

    def _get_cred_file(self, email: str) -> Path:
        """Get credential file path for email"""
        email_hash = hashlib.sha256(email.lower().encode()).hexdigest()[:16]
        return self._creds_dir / f"cred_{email_hash}.enc"

    def save_credential(
        self,
        email: str,
        password: str,
        totp_secret: Optional[str] = None
    ) -> bool:
        """
        Save credential for an account

        Args:
            email: Google account email
            password: Account password
            totp_secret: Optional TOTP secret (Base32 encoded)

        Returns:
            True if saved successfully
        """
        try:
            credential = Credential(
                email=email.lower().strip(),
                password=password,
                totp_secret=totp_secret.strip() if totp_secret else None,
                created_at=datetime.now(),
                last_used=None
            )

            cred_file = self._get_cred_file(email)
            cred_data = asdict(credential)

            # Convert datetime to ISO format
            if cred_data["created_at"]:
                cred_data["created_at"] = cred_data["created_at"].isoformat()
            if cred_data["last_used"]:
                cred_data["last_used"] = cred_data["last_used"].isoformat()

            if self._dpapi:
                # Encrypt and save (data first, then file_path)
                self._dpapi.save_encrypted_file(cred_data, cred_file)
            else:
                # Fallback to plain JSON (not recommended)
                with open(cred_file, "w", encoding="utf-8") as f:
                    json.dump(cred_data, f)

            logger.info(f"Credential saved for {email}")
            return True

        except Exception as e:
            logger.error(f"Failed to save credential: {e}")
            return False

    def load_credential(self, email: str) -> Optional[Credential]:
        """
        Load credential for an account

        Args:
            email: Google account email

        Returns:
            Credential object or None if not found
        """
        try:
            cred_file = self._get_cred_file(email)

            if not cred_file.exists():
                return None

            if self._dpapi:
                cred_data = self._dpapi.load_encrypted_file(cred_file)
            else:
                with open(cred_file, "r", encoding="utf-8") as f:
                    cred_data = json.load(f)

            if not cred_data:
                return None

            # Parse datetime fields
            if cred_data.get("created_at"):
                cred_data["created_at"] = datetime.fromisoformat(cred_data["created_at"])
            if cred_data.get("last_used"):
                cred_data["last_used"] = datetime.fromisoformat(cred_data["last_used"])

            return Credential(**cred_data)

        except Exception as e:
            logger.error(f"Failed to load credential: {e}")
            return None

    def has_credential(self, email: str) -> bool:
        """Check if credential exists for email"""
        cred_file = self._get_cred_file(email)
        return cred_file.exists()

    def delete_credential(self, email: str) -> bool:
        """Delete credential for an account"""
        try:
            cred_file = self._get_cred_file(email)
            if cred_file.exists():
                cred_file.unlink()
                logger.info(f"Credential deleted for {email}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete credential: {e}")
            return False

    def update_last_used(self, email: str) -> None:
        """Update last used timestamp"""
        credential = self.load_credential(email)
        if credential:
            credential.last_used = datetime.now()
            self.save_credential(
                credential.email,
                credential.password,
                credential.totp_secret
            )

    def get_totp_code(self, email: str) -> Optional[str]:
        """
        Get current TOTP code for an account

        Args:
            email: Google account email

        Returns:
            6-digit TOTP code or None
        """
        credential = self.load_credential(email)
        if credential:
            return credential.get_totp_code()
        return None

    def list_credentials(self) -> List[CredentialSummary]:
        """
        List all saved credentials (without sensitive information)

        Returns:
            List of CredentialSummary objects sorted by created_at (oldest first)
        """
        summaries = []

        # Iterate through all credential files
        for cred_file in self._creds_dir.glob("cred_*.enc"):
            try:
                if self._dpapi:
                    cred_data = self._dpapi.load_encrypted_file(cred_file)
                else:
                    with open(cred_file, "r", encoding="utf-8") as f:
                        cred_data = json.load(f)

                if not cred_data:
                    continue

                # Parse datetime fields
                created_at = None
                last_used = None
                if cred_data.get("created_at"):
                    created_at = datetime.fromisoformat(cred_data["created_at"])
                if cred_data.get("last_used"):
                    last_used = datetime.fromisoformat(cred_data["last_used"])

                summaries.append(CredentialSummary(
                    email=cred_data["email"],
                    has_totp=bool(cred_data.get("totp_secret")),
                    created_at=created_at,
                    last_used=last_used
                ))

            except Exception as e:
                logger.warning(f"Failed to read credential file {cred_file}: {e}")
                continue

        # Sort by created_at (oldest first, as per user preference)
        summaries.sort(key=lambda x: x.created_at or datetime.min)
        return summaries


# Singleton instance
_credentials_manager: Optional[CredentialsManager] = None


def get_credentials_manager() -> CredentialsManager:
    """Get singleton credentials manager instance"""
    global _credentials_manager
    if _credentials_manager is None:
        _credentials_manager = CredentialsManager()
    return _credentials_manager
