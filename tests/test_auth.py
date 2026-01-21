"""
Tests for Authentication Module

适配 DrissionPage 同步 API
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from enum import Enum


class TestGoogleAuthStateMachine:
    """Test cases for GoogleAuthStateMachine"""

    @pytest.fixture
    def mock_browser_manager(self):
        """Create mock browser manager"""
        manager = MagicMock()
        manager.is_running = False
        manager.page = None
        # DrissionPage 使用同步 API
        manager.start = Mock(return_value=MagicMock())
        manager.stop = Mock()
        return manager

    @pytest.fixture
    def mock_session_manager(self):
        """Create mock session manager"""
        manager = MagicMock()
        manager.has_valid_session.return_value = False
        # 返回 Path 对象而不是 session data
        manager.get_profile_path.return_value = MagicMock()
        manager.save_session_metadata.return_value = True
        manager.delete_session.return_value = True
        return manager

    @pytest.fixture
    def auth_machine(self, mock_browser_manager, mock_session_manager):
        """Create auth state machine with mocks"""
        from src.automation.google_auth import GoogleAuthStateMachine

        machine = GoogleAuthStateMachine(
            mock_browser_manager,
            mock_session_manager
        )
        return machine

    def test_initial_state(self, auth_machine):
        """Test initial state is INIT"""
        from src.automation.google_auth import AuthState

        assert auth_machine.state == AuthState.INIT
        assert not auth_machine.is_logged_in

    def test_state_change_callback(self, auth_machine):
        """Test state change callback is called"""
        from src.automation.google_auth import AuthState

        callback = Mock()
        auth_machine.set_callbacks(on_state_change=callback)

        auth_machine._set_state(AuthState.CHECKING_SESSION)

        callback.assert_called_once_with(AuthState.CHECKING_SESSION)

    def test_get_state_description(self, auth_machine):
        """Test state descriptions"""
        from src.automation.google_auth import AuthState

        auth_machine._set_state(AuthState.WAITING_MANUAL_LOGIN)
        description = auth_machine.get_state_description()

        assert "Waiting" in description or "等待" in description or "manual" in description.lower()


class TestChallengeType:
    """Test ChallengeType enum"""

    def test_challenge_types_exist(self):
        """Test all expected challenge types exist"""
        from src.automation.google_auth import ChallengeType

        assert hasattr(ChallengeType, 'NONE')
        assert hasattr(ChallengeType, 'CAPTCHA')
        assert hasattr(ChallengeType, 'PHONE_VERIFY')
        assert hasattr(ChallengeType, 'DEVICE_PROMPT')
        assert hasattr(ChallengeType, 'SECURITY_KEY')
        assert hasattr(ChallengeType, 'TOTP')


class TestAuthResult:
    """Test AuthResult dataclass"""

    def test_auth_result_success(self):
        """Test successful auth result"""
        from src.automation.google_auth import AuthResult, AuthState

        result = AuthResult(
            success=True,
            state=AuthState.LOGGED_IN,
            email="test@gmail.com"
        )

        assert result.success is True
        assert result.email == "test@gmail.com"
        assert result.error_message is None

    def test_auth_result_failure(self):
        """Test failed auth result"""
        from src.automation.google_auth import AuthResult, AuthState

        result = AuthResult(
            success=False,
            state=AuthState.LOGIN_FAILED,
            error_message="Invalid credentials"
        )

        assert result.success is False
        assert result.error_message == "Invalid credentials"
