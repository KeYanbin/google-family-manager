"""
Session Manager Module
使用浏览器 Profile 目录进行会话持久化

DrissionPage 使用真实的浏览器 Profile 目录，会话数据自然保存在 Chrome/Edge 中
这比 Playwright 的 storage_state 更加真实和持久
"""

import hashlib
import shutil
from pathlib import Path
from typing import Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
import json

from ..utils.config import Config
from ..utils.logger import get_logger, log_operation_start, log_operation_success, log_operation_error
from ..utils.errors import SessionError

logger = get_logger(__name__)


@dataclass
class SessionInfo:
    """Session metadata"""
    email: str
    created_at: datetime
    last_used: datetime
    expires_at: datetime
    profile_path: str
    is_valid: bool = True

    @property
    def is_expired(self) -> bool:
        """Check if session has expired"""
        return datetime.now() > self.expires_at

    @property
    def remaining_hours(self) -> float:
        """Hours remaining until expiration"""
        delta = self.expires_at - datetime.now()
        return max(0, delta.total_seconds() / 3600)


class SessionManager:
    """
    Manages browser profile-based session storage

    DrissionPage 使用真实浏览器 Profile，会话管理更简单：
    - Profile 目录保存所有 cookies、localStorage、登录状态
    - 每个账号对应一个独立的 Profile 目录
    - 无需 DPAPI 加密（Profile 是浏览器原生格式）

    Features:
    - Profile-based session persistence
    - Automatic session expiration handling
    - Multiple account session support
    """

    # Metadata file name
    METADATA_FILE = "session_meta.json"

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize session manager

        Args:
            config: Application configuration
        """
        self.config = config or Config.get_instance()
        self._session_dir: Optional[Path] = None

    @property
    def session_dir(self) -> Path:
        """Get session storage directory"""
        if self._session_dir is None:
            self._session_dir = self.config.get_session_dir()
            self._session_dir.mkdir(parents=True, exist_ok=True)
        return self._session_dir

    def _get_email_hash(self, email: str) -> str:
        """Get hash of email for directory naming"""
        return hashlib.sha256(email.lower().encode()).hexdigest()[:16]

    def _get_profile_path(self, email: str) -> Path:
        """
        Get path to browser profile directory for an email

        Args:
            email: User email address

        Returns:
            Path to profile directory
        """
        email_hash = self._get_email_hash(email)
        return self.session_dir / f"profile_{email_hash}"

    def _get_metadata_path(self, email: str) -> Path:
        """Get path to metadata file for an email"""
        profile_path = self._get_profile_path(email)
        return profile_path / self.METADATA_FILE

    def get_profile_path(self, email: str) -> Path:
        """
        Get or create browser profile path for an email

        This is the main method used by BrowserManager to get the user data path

        Args:
            email: User email address

        Returns:
            Path to profile directory
        """
        profile_path = self._get_profile_path(email)
        profile_path.mkdir(parents=True, exist_ok=True)
        return profile_path

    def save_session_metadata(
        self,
        email: str,
        max_age_hours: Optional[int] = None
    ) -> bool:
        """
        Save session metadata (call after successful login)

        Args:
            email: User email address
            max_age_hours: Session lifetime (uses config default if not specified)

        Returns:
            True if saved successfully
        """
        log_operation_start("Save session metadata", email)

        try:
            # Calculate expiration
            max_age = max_age_hours or self.config.session.max_age_hours
            expires_at = datetime.now() + timedelta(hours=max_age)

            profile_path = self._get_profile_path(email)
            profile_path.mkdir(parents=True, exist_ok=True)

            # Save metadata
            metadata = {
                "email": email,
                "created_at": datetime.now().isoformat(),
                "last_used": datetime.now().isoformat(),
                "expires_at": expires_at.isoformat(),
                "profile_path": str(profile_path),
                "is_valid": True
            }

            metadata_path = self._get_metadata_path(email)
            with open(metadata_path, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2)

            log_operation_success("Save session metadata", f"Expires in {max_age}h")
            return True

        except IOError as e:
            log_operation_error("Save session metadata", e)
            raise SessionError(f"Failed to save session metadata: {e}", original_error=e)

    def get_session_info(self, email: str) -> Optional[SessionInfo]:
        """
        Get session metadata without loading full session

        Args:
            email: User email address

        Returns:
            SessionInfo object, or None if no session
        """
        metadata_path = self._get_metadata_path(email)

        if not metadata_path.exists():
            return None

        try:
            with open(metadata_path, "r", encoding="utf-8") as f:
                metadata = json.load(f)

            return SessionInfo(
                email=metadata["email"],
                created_at=datetime.fromisoformat(metadata["created_at"]),
                last_used=datetime.fromisoformat(metadata["last_used"]),
                expires_at=datetime.fromisoformat(metadata["expires_at"]),
                profile_path=metadata["profile_path"],
                is_valid=metadata.get("is_valid", True)
            )

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning(f"Failed to read session metadata: {e}")
            return None

    def has_valid_session(self, email: str) -> bool:
        """
        Check if a valid session exists for the email

        Args:
            email: User email address

        Returns:
            True if valid session exists
        """
        session_info = self.get_session_info(email)
        if session_info is None:
            return False

        # Check if profile directory exists
        profile_path = self._get_profile_path(email)
        if not profile_path.exists():
            return False

        return session_info.is_valid and not session_info.is_expired

    def delete_session(self, email: str) -> bool:
        """
        Delete session data (removes entire profile directory)

        Args:
            email: User email address

        Returns:
            True if deleted
        """
        log_operation_start("Delete session", email)

        try:
            profile_path = self._get_profile_path(email)

            if profile_path.exists():
                shutil.rmtree(profile_path)

            log_operation_success("Delete session", email)
            return True

        except IOError as e:
            log_operation_error("Delete session", e)
            return False

    def invalidate_session(self, email: str) -> None:
        """
        Mark session as invalid without deleting

        Args:
            email: User email address
        """
        metadata_path = self._get_metadata_path(email)

        if metadata_path.exists():
            try:
                with open(metadata_path, "r", encoding="utf-8") as f:
                    metadata = json.load(f)

                metadata["is_valid"] = False

                with open(metadata_path, "w", encoding="utf-8") as f:
                    json.dump(metadata, f, indent=2)

                logger.info(f"Session invalidated for {email}")

            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Failed to invalidate session: {e}")

    def list_sessions(self) -> list[SessionInfo]:
        """
        List all stored sessions

        Returns:
            List of SessionInfo objects
        """
        sessions = []

        for profile_dir in self.session_dir.glob("profile_*"):
            metadata_file = profile_dir / self.METADATA_FILE
            if metadata_file.exists():
                try:
                    with open(metadata_file, "r", encoding="utf-8") as f:
                        metadata = json.load(f)

                    sessions.append(SessionInfo(
                        email=metadata["email"],
                        created_at=datetime.fromisoformat(metadata["created_at"]),
                        last_used=datetime.fromisoformat(metadata["last_used"]),
                        expires_at=datetime.fromisoformat(metadata["expires_at"]),
                        profile_path=metadata["profile_path"],
                        is_valid=metadata.get("is_valid", True)
                    ))

                except (json.JSONDecodeError, KeyError, ValueError):
                    continue

        return sessions

    def cleanup_expired(self) -> int:
        """
        Remove all expired sessions

        Returns:
            Number of sessions removed
        """
        removed = 0
        for session_info in self.list_sessions():
            if session_info.is_expired:
                if self.delete_session(session_info.email):
                    removed += 1

        if removed > 0:
            logger.info(f"Cleaned up {removed} expired sessions")

        return removed

    def update_last_used(self, email: str) -> None:
        """Update last used timestamp for session"""
        metadata_path = self._get_metadata_path(email)

        if metadata_path.exists():
            try:
                with open(metadata_path, "r", encoding="utf-8") as f:
                    metadata = json.load(f)

                metadata["last_used"] = datetime.now().isoformat()

                with open(metadata_path, "w", encoding="utf-8") as f:
                    json.dump(metadata, f, indent=2)

            except (json.JSONDecodeError, IOError):
                pass


# Singleton instance
_session_manager: Optional[SessionManager] = None


def get_session_manager() -> SessionManager:
    """Get the singleton session manager instance"""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
