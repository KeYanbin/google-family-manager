"""
Tests for Automation Module

适配 DrissionPage 同步 API
"""

import pytest
from unittest.mock import Mock, MagicMock, patch


class TestBrowserManager:
    """Test cases for BrowserManager"""

    @pytest.fixture
    def browser_manager(self):
        """Create browser manager instance"""
        from src.automation.browser import BrowserManager
        return BrowserManager()

    def test_initial_state(self, browser_manager):
        """Test initial state"""
        assert browser_manager.is_running is False
        assert browser_manager.page is None
        # DrissionPage 使用 browser 而不是 context
        assert browser_manager.browser is None

    def test_set_callbacks(self, browser_manager):
        """Test setting callbacks"""
        on_load = Mock()
        on_error = Mock()

        browser_manager.set_callbacks(
            on_page_load=on_load,
            on_error=on_error
        )

        assert browser_manager._on_page_load == on_load
        assert browser_manager._on_error == on_error


class TestFamilyManager:
    """Test cases for FamilyManager"""

    @pytest.fixture
    def mock_browser_manager(self):
        """Create mock browser manager"""
        manager = MagicMock()
        manager.is_running = True
        manager.page = MagicMock()
        return manager

    @pytest.fixture
    def family_manager(self, mock_browser_manager):
        """Create family manager with mock"""
        from src.automation.family_manager import FamilyManager
        return FamilyManager(mock_browser_manager)

    def test_initial_state(self, family_manager):
        """Test initial state"""
        assert family_manager.is_running is False

    def test_set_callbacks(self, family_manager):
        """Test setting callbacks"""
        on_progress = Mock()
        on_result = Mock()
        on_error = Mock()

        family_manager.set_callbacks(
            on_progress=on_progress,
            on_member_result=on_result,
            on_error=on_error
        )

        assert family_manager._on_progress == on_progress
        assert family_manager._on_member_result == on_result
        assert family_manager._on_error == on_error

    def test_stop_request(self, family_manager):
        """Test stop request"""
        family_manager._is_running = True
        family_manager.stop()

        assert family_manager._stop_requested is True


class TestLocators:
    """Test cases for page locators"""

    def test_login_page_locators_exist(self):
        """Test login page locators are defined"""
        from src.automation.locators.login_page import LoginPageLocators

        assert hasattr(LoginPageLocators, 'EMAIL_INPUT')
        assert hasattr(LoginPageLocators, 'PASSWORD_INPUT')
        assert hasattr(LoginPageLocators, 'TOTP_INPUT')

    def test_family_page_locators_exist(self):
        """Test family page locators are defined"""
        from src.automation.locators.family_page import FamilyPageLocators

        assert hasattr(FamilyPageLocators, 'INVITE_BUTTON')
        assert hasattr(FamilyPageLocators, 'EMAIL_INPUT')
        assert hasattr(FamilyPageLocators, 'SEND_INVITE_BUTTON')

    def test_locator_has_fallbacks(self):
        """Test locators have fallback selectors"""
        from src.automation.locators.login_page import LoginPageLocators

        locator = LoginPageLocators.EMAIL_INPUT
        assert len(locator.fallbacks) > 0
        assert len(locator.all_selectors()) > 1

    def test_get_challenge_locators(self):
        """Test getting challenge locators"""
        from src.automation.locators.login_page import LoginPageLocators

        challenges = LoginPageLocators.get_challenge_locators()
        assert len(challenges) > 0

    def test_get_error_locators(self):
        """Test getting error locators"""
        from src.automation.locators.family_page import FamilyPageLocators

        errors = FamilyPageLocators.get_error_locators()
        assert len(errors) > 0
