"""
Account Manager Tests
Tests for multi-account management functionality
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from pathlib import Path
from datetime import datetime, timedelta
import tempfile
import json

from src.models.account import Account, AccountStatus, SwitchResult
from src.automation.credentials import CredentialSummary


class TestAccountModel:
    """Test Account data model"""

    def test_account_creation(self):
        """Test creating an Account instance"""
        account = Account(
            email="test@example.com",
            status=AccountStatus.LOGGED_IN,
            has_credentials=True,
            has_totp=True,
            has_session=True
        )

        assert account.email == "test@example.com"
        assert account.status == AccountStatus.LOGGED_IN
        assert account.has_credentials is True
        assert account.has_totp is True

    def test_account_display_name(self):
        """Test display name extraction"""
        account = Account(
            email="john.doe@gmail.com",
            status=AccountStatus.SAVED
        )

        assert account.display_name == "john.doe"

    def test_account_domain(self):
        """Test domain extraction"""
        account = Account(
            email="user@example.org",
            status=AccountStatus.SAVED
        )

        assert account.domain == "example.org"

    def test_account_status_properties(self):
        """Test status icon and color properties"""
        account = Account(
            email="test@example.com",
            status=AccountStatus.LOGGED_IN
        )

        assert account.status_icon == "●"
        assert account.status_color == "#4CAF50"  # Green
        assert account.status_text == "已登录"

    def test_account_is_logged_in(self):
        """Test is_logged_in property"""
        logged_in = Account(email="a@b.com", status=AccountStatus.LOGGED_IN)
        saved = Account(email="a@b.com", status=AccountStatus.SAVED)

        assert logged_in.is_logged_in is True
        assert saved.is_logged_in is False

    def test_account_needs_login(self):
        """Test needs_login property"""
        logged_in = Account(email="a@b.com", status=AccountStatus.LOGGED_IN)
        saved = Account(email="a@b.com", status=AccountStatus.SAVED)
        expired = Account(email="a@b.com", status=AccountStatus.EXPIRED)

        assert logged_in.needs_login is False
        assert saved.needs_login is True
        assert expired.needs_login is True

    def test_format_last_used_never(self):
        """Test format_last_used when never used"""
        account = Account(email="a@b.com", status=AccountStatus.SAVED, last_used=None)
        assert account.format_last_used() == "从未使用"

    def test_format_last_used_recent(self):
        """Test format_last_used for recent times"""
        now = datetime.now()

        # Just now
        account = Account(email="a@b.com", status=AccountStatus.SAVED, last_used=now)
        assert "刚刚" in account.format_last_used()

        # Minutes ago
        account2 = Account(
            email="a@b.com",
            status=AccountStatus.SAVED,
            last_used=now - timedelta(minutes=30)
        )
        assert "分钟前" in account2.format_last_used()

        # Hours ago
        account3 = Account(
            email="a@b.com",
            status=AccountStatus.SAVED,
            last_used=now - timedelta(hours=5)
        )
        assert "小时前" in account3.format_last_used()


class TestAccountStatus:
    """Test AccountStatus enum"""

    def test_status_values(self):
        """Test all status values exist"""
        assert AccountStatus.LOGGED_IN.value == "logged_in"
        assert AccountStatus.SAVED.value == "saved"
        assert AccountStatus.EXPIRED.value == "expired"
        assert AccountStatus.ERROR.value == "error"

    def test_status_description(self):
        """Test status descriptions"""
        assert AccountStatus.LOGGED_IN.description == "已登录"
        assert AccountStatus.SAVED.description == "已保存"
        assert AccountStatus.EXPIRED.description == "会话过期"
        assert AccountStatus.ERROR.description == "异常状态"

    def test_status_colors(self):
        """Test status colors"""
        assert AccountStatus.LOGGED_IN.color == "#4CAF50"  # Green
        assert AccountStatus.SAVED.color == "#9E9E9E"      # Gray
        assert AccountStatus.EXPIRED.color == "#FF9800"    # Orange
        assert AccountStatus.ERROR.color == "#F44336"      # Red

    def test_status_icons(self):
        """Test status icons"""
        assert AccountStatus.LOGGED_IN.icon == "●"
        assert AccountStatus.SAVED.icon == "○"
        assert AccountStatus.EXPIRED.icon == "◐"
        assert AccountStatus.ERROR.icon == "✕"


class TestSwitchResult:
    """Test SwitchResult data class"""

    def test_switch_result_ok(self):
        """Test creating successful switch result"""
        account = Account(email="a@b.com", status=AccountStatus.LOGGED_IN)
        result = SwitchResult.ok(account)

        assert result.success is True
        assert result.needs_login is False
        assert result.account == account

    def test_switch_result_ok_needs_login(self):
        """Test switch result that needs login"""
        account = Account(email="a@b.com", status=AccountStatus.SAVED)
        result = SwitchResult.ok(account, needs_login=True)

        assert result.success is True
        assert result.needs_login is True

    def test_switch_result_error(self):
        """Test creating error switch result"""
        result = SwitchResult.error("Account not found")

        assert result.success is False
        assert result.error_message == "Account not found"


class TestCredentialSummary:
    """Test CredentialSummary data class"""

    def test_credential_summary_creation(self):
        """Test creating a CredentialSummary"""
        summary = CredentialSummary(
            email="test@example.com",
            has_totp=True,
            created_at=datetime.now(),
            last_used=None
        )

        assert summary.email == "test@example.com"
        assert summary.has_totp is True
        assert summary.last_used is None


class TestAccountManagerIntegration:
    """Integration tests for AccountManager (with mocked dependencies)"""

    def test_account_manager_initialization(self):
        """Test AccountManager can be initialized"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.account_manager import AccountManager

            mock_config = Mock()
            mock_config.session.storage_dir = tempfile.mkdtemp()

            # Create manager (will fail to load state, but should not crash)
            manager = AccountManager(config=mock_config)

            assert manager._current_account is None

    def test_account_manager_add_account(self):
        """Test adding an account"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.account_manager import AccountManager

            mock_config = Mock()
            mock_config.session.storage_dir = tempfile.mkdtemp()

            manager = AccountManager(config=mock_config)

            # Mock the credentials manager
            manager._credentials = Mock()
            manager._credentials.save_credential = Mock(return_value=True)

            # Add account
            result = manager.add_account("test@example.com", "password123", "TOTPSECRET")

            assert result is True
            manager._credentials.save_credential.assert_called_once_with(
                "test@example.com", "password123", "TOTPSECRET"
            )

    def test_account_manager_remove_account(self):
        """Test removing an account"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.account_manager import AccountManager

            mock_config = Mock()
            mock_config.session.storage_dir = tempfile.mkdtemp()

            manager = AccountManager(config=mock_config)

            # Mock dependencies
            manager._credentials = Mock()
            manager._credentials.has_credential = Mock(return_value=True)
            manager._credentials.delete_credential = Mock(return_value=True)
            manager._sessions = Mock()
            manager._sessions.delete_session = Mock(return_value=True)

            # Remove account with session deletion
            result = manager.remove_account("test@example.com", remove_session=True)

            assert result is True
            manager._credentials.delete_credential.assert_called_once()
            manager._sessions.delete_session.assert_called_once()

    def test_account_manager_remove_account_preserve_session(self):
        """Test removing account while preserving session (default behavior)"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.account_manager import AccountManager

            mock_config = Mock()
            mock_config.session.storage_dir = tempfile.mkdtemp()

            manager = AccountManager(config=mock_config)

            # Mock dependencies
            manager._credentials = Mock()
            manager._credentials.has_credential = Mock(return_value=True)
            manager._credentials.delete_credential = Mock(return_value=True)
            manager._sessions = Mock()

            # Remove account without session deletion (default)
            result = manager.remove_account("test@example.com", remove_session=False)

            assert result is True
            manager._credentials.delete_credential.assert_called_once()
            manager._sessions.delete_session.assert_not_called()

    def test_account_manager_current_account(self):
        """Test current account management"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.account_manager import AccountManager

            mock_config = Mock()
            mock_config.session.storage_dir = tempfile.mkdtemp()

            manager = AccountManager(config=mock_config)

            # Initially no current account
            assert manager.get_current_account() is None

            # Set current account
            manager.set_current_account("user@example.com")

            assert manager.get_current_account() == "user@example.com"

    def test_account_manager_list_accounts_empty(self):
        """Test listing accounts when empty"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.account_manager import AccountManager

            mock_config = Mock()
            mock_config.session.storage_dir = tempfile.mkdtemp()

            manager = AccountManager(config=mock_config)

            # Mock empty credentials and sessions
            manager._credentials = Mock()
            manager._credentials.list_credentials = Mock(return_value=[])
            manager._sessions = Mock()
            manager._sessions.list_sessions = Mock(return_value=[])

            accounts = manager.list_accounts()

            assert accounts == []

    def test_account_manager_list_accounts_with_data(self):
        """Test listing accounts with saved data"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.account_manager import AccountManager

            mock_config = Mock()
            mock_config.session.storage_dir = tempfile.mkdtemp()

            manager = AccountManager(config=mock_config)

            # Mock credentials
            mock_cred1 = CredentialSummary(
                email="user1@example.com",
                has_totp=True,
                created_at=datetime.now() - timedelta(days=10),
                last_used=datetime.now() - timedelta(hours=2)
            )
            mock_cred2 = CredentialSummary(
                email="user2@example.com",
                has_totp=False,
                created_at=datetime.now() - timedelta(days=5),
                last_used=None
            )

            manager._credentials = Mock()
            manager._credentials.list_credentials = Mock(return_value=[mock_cred1, mock_cred2])

            # Mock sessions (user1 has valid session)
            mock_session = Mock()
            mock_session.email = "user1@example.com"
            mock_session.is_valid = True
            mock_session.is_expired = False
            mock_session.expires_at = datetime.now() + timedelta(hours=24)
            mock_session.last_used = datetime.now() - timedelta(hours=1)
            mock_session.created_at = datetime.now() - timedelta(days=10)

            manager._sessions = Mock()
            manager._sessions.list_sessions = Mock(return_value=[mock_session])

            accounts = manager.list_accounts()

            assert len(accounts) == 2

            # User1 should be logged in (has valid session)
            user1 = next(a for a in accounts if a.email == "user1@example.com")
            assert user1.status == AccountStatus.LOGGED_IN
            assert user1.has_totp is True
            assert user1.has_session is True

            # User2 should be saved (no session)
            user2 = next(a for a in accounts if a.email == "user2@example.com")
            assert user2.status == AccountStatus.SAVED
            assert user2.has_totp is False
            assert user2.has_session is False


class TestCredentialsManagerListCredentials:
    """Test CredentialsManager.list_credentials method"""

    def test_list_credentials_empty(self):
        """Test listing credentials when directory is empty"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.credentials import CredentialsManager

            mock_config = Mock()
            mock_config.session.storage_dir = tempfile.mkdtemp()

            manager = CredentialsManager(config=mock_config)

            result = manager.list_credentials()

            assert result == []
