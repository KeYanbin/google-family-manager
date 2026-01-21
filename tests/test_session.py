"""
Tests for Session Management

适配 DrissionPage 浏览器配置文件会话管理
"""

import pytest
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import json


class TestSessionManager:
    """Test cases for SessionManager"""

    @pytest.fixture
    def session_manager(self, tmp_path):
        """Create SessionManager with temporary directory"""
        from src.automation.session import SessionManager
        from src.utils.config import Config

        config = Config()
        config.session.storage_dir = str(tmp_path / "sessions")

        manager = SessionManager(config)
        manager._session_dir = tmp_path / "sessions"
        manager._session_dir.mkdir(parents=True, exist_ok=True)

        return manager

    def test_get_profile_path(self, session_manager):
        """Test getting profile path for an email"""
        email = "test@gmail.com"

        profile_path = session_manager.get_profile_path(email)

        assert profile_path.exists()
        assert profile_path.is_dir()

    def test_profile_path_consistency(self, session_manager):
        """Test that same email always gets same profile path"""
        email = "test@gmail.com"

        path1 = session_manager.get_profile_path(email)
        path2 = session_manager.get_profile_path(email)

        assert path1 == path2

    def test_different_emails_different_paths(self, session_manager):
        """Test that different emails get different profile paths"""
        email1 = "user1@gmail.com"
        email2 = "user2@gmail.com"

        path1 = session_manager.get_profile_path(email1)
        path2 = session_manager.get_profile_path(email2)

        assert path1 != path2

    def test_save_session_metadata(self, session_manager):
        """Test saving session metadata"""
        email = "test@gmail.com"

        result = session_manager.save_session_metadata(email)

        assert result is True

    def test_has_valid_session_no_session(self, session_manager):
        """Test checking session when none exists"""
        result = session_manager.has_valid_session("nonexistent@gmail.com")
        assert result is False

    def test_session_info_expired(self):
        """Test SessionInfo expiration detection"""
        from src.automation.session import SessionInfo

        info = SessionInfo(
            email="test@gmail.com",
            created_at=datetime.now() - timedelta(hours=48),
            last_used=datetime.now() - timedelta(hours=24),
            expires_at=datetime.now() - timedelta(hours=1),
            is_valid=True
        )

        assert info.is_expired is True
        assert info.remaining_hours == 0

    def test_session_info_not_expired(self):
        """Test SessionInfo when not expired"""
        from src.automation.session import SessionInfo

        info = SessionInfo(
            email="test@gmail.com",
            created_at=datetime.now(),
            last_used=datetime.now(),
            expires_at=datetime.now() + timedelta(hours=12),
            is_valid=True
        )

        assert info.is_expired is False
        assert info.remaining_hours > 0


class TestSessionInfoDataclass:
    """Test SessionInfo dataclass"""

    def test_session_info_creation(self):
        """Test creating SessionInfo"""
        from src.automation.session import SessionInfo

        now = datetime.now()
        info = SessionInfo(
            email="test@example.com",
            created_at=now,
            last_used=now,
            expires_at=now + timedelta(hours=24)
        )

        assert info.email == "test@example.com"
        assert info.is_valid is True
        assert not info.is_expired
