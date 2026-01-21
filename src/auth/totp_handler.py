"""
TOTP Handler Module
Two-factor authentication handling (Advanced Mode only)
"""

import time
from typing import Optional

try:
    import pyotp
    PYOTP_AVAILABLE = True
except ImportError:
    PYOTP_AVAILABLE = False

from ..utils.logger import get_logger

logger = get_logger(__name__)


class TOTPHandler:
    """
    TOTP (Time-based One-Time Password) Handler

    Generates 2FA codes for Google Authenticator compatible services.
    Only used in Advanced Mode.
    """

    def __init__(self, secret: Optional[str] = None):
        """
        Initialize TOTP handler

        Args:
            secret: TOTP secret key (Base32 encoded)
        """
        if not PYOTP_AVAILABLE:
            raise ImportError("pyotp is required for TOTP handling")

        self._secret = secret
        self._totp: Optional[pyotp.TOTP] = None

        if secret:
            self.set_secret(secret)

    def set_secret(self, secret: str) -> None:
        """
        Set the TOTP secret

        Args:
            secret: Base32 encoded secret key
        """
        # Clean up secret (remove spaces and dashes)
        clean_secret = secret.replace(" ", "").replace("-", "").upper()

        try:
            self._totp = pyotp.TOTP(clean_secret)
            self._secret = clean_secret
            logger.debug("TOTP secret configured")
        except Exception as e:
            raise ValueError(f"Invalid TOTP secret: {e}")

    def get_code(self) -> str:
        """
        Get current TOTP code

        Returns:
            6-digit TOTP code

        Raises:
            ValueError: If no secret is configured
        """
        if not self._totp:
            raise ValueError("TOTP secret not configured")

        return self._totp.now()

    def get_code_with_remaining(self) -> tuple[str, int]:
        """
        Get current TOTP code and remaining validity time

        Returns:
            Tuple of (code, remaining_seconds)
        """
        if not self._totp:
            raise ValueError("TOTP secret not configured")

        code = self._totp.now()
        remaining = 30 - (int(time.time()) % 30)

        return code, remaining

    def verify_code(self, code: str) -> bool:
        """
        Verify a TOTP code

        Args:
            code: Code to verify

        Returns:
            True if code is valid
        """
        if not self._totp:
            return False

        return self._totp.verify(code)

    def is_configured(self) -> bool:
        """Check if TOTP is configured"""
        return self._totp is not None

    @staticmethod
    def is_available() -> bool:
        """Check if TOTP functionality is available"""
        return PYOTP_AVAILABLE

    @staticmethod
    def generate_secret() -> str:
        """
        Generate a new random TOTP secret

        Returns:
            Base32 encoded secret
        """
        if not PYOTP_AVAILABLE:
            raise ImportError("pyotp is required")

        return pyotp.random_base32()

    @staticmethod
    def get_provisioning_uri(secret: str, email: str, issuer: str = "GoogleFamilyManager") -> str:
        """
        Get provisioning URI for QR code generation

        Args:
            secret: TOTP secret
            email: Account email
            issuer: App name

        Returns:
            otpauth:// URI
        """
        if not PYOTP_AVAILABLE:
            raise ImportError("pyotp is required")

        totp = pyotp.TOTP(secret)
        return totp.provisioning_uri(name=email, issuer_name=issuer)
