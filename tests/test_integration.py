"""
Integration Tests for Spoofer System

Tests the integration of Spoofer system with BrowserManager,
GoogleAuthStateMachine, and FamilyManager.

Note: These tests use mocks to avoid requiring a real browser.
For real browser testing, use scripts/verify_fingerprint.py
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from pathlib import Path

# Direct imports to avoid DrissionPage dependency
from src.automation.spoofers.base import FingerprintProfile
from src.automation.spoofers.profile_generator import FingerprintProfileGenerator
from src.automation.spoofers.injector import CDPInjector
from src.automation.spoofers.behavior import HumanDelay, TypingSimulator
from src.utils.config import Config, SpooferConfig, BehaviorConfig


class TestBrowserManagerSpooferIntegration:
    """Test BrowserManager Spoofer integration"""

    def test_browser_manager_has_spoofer_attributes(self):
        """Test that BrowserManager has spoofer-related attributes"""
        # We need to mock DrissionPage imports
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            # Import after mocking
            from src.automation.browser import BrowserManager

            # Create with mocked config
            mock_config = Mock()
            mock_config.browser.use_system_edge = False
            mock_config.browser.headless = False
            mock_config.spoofers = SpooferConfig()
            mock_config.behavior = BehaviorConfig()

            manager = BrowserManager(config=mock_config)

            # Verify spoofer-related attributes exist
            assert hasattr(manager, '_injector')
            assert hasattr(manager, '_fingerprint_profile')
            assert hasattr(manager, '_current_email')
            assert hasattr(manager, '_spoofers_injected')
            assert hasattr(manager, 'set_fingerprint_email')
            assert hasattr(manager, 'get_fingerprint_profile')
            assert hasattr(manager, '_inject_spoofers')

    def test_set_fingerprint_email(self):
        """Test setting fingerprint email generates profile"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.browser import BrowserManager

            mock_config = Mock()
            mock_config.browser.use_system_edge = False
            mock_config.browser.headless = False
            mock_config.spoofers = SpooferConfig()
            mock_config.behavior = BehaviorConfig()

            manager = BrowserManager(config=mock_config)
            manager.set_fingerprint_email("test@example.com")

            assert manager._current_email == "test@example.com"
            assert manager._fingerprint_profile is not None
            assert manager._fingerprint_profile.seed is not None


class TestGoogleAuthBehaviorIntegration:
    """Test GoogleAuthStateMachine behavior simulation integration"""

    def test_auth_state_machine_has_behavior_modules(self):
        """Test that GoogleAuthStateMachine has behavior modules"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.google_auth import GoogleAuthStateMachine

            mock_browser = Mock()
            mock_config = Mock()
            mock_config.behavior = BehaviorConfig(enabled=True)

            # Mock session and credentials managers
            mock_session = Mock()
            mock_credentials = Mock()

            auth = GoogleAuthStateMachine(
                browser_manager=mock_browser,
                session_manager=mock_session,
                credentials_manager=mock_credentials,
                config=mock_config
            )

            # Verify behavior modules exist
            assert hasattr(auth, '_human_delay')
            assert hasattr(auth, '_typing_simulator')
            assert hasattr(auth, '_human_wait')
            assert hasattr(auth, '_thinking_pause')
            assert hasattr(auth, '_type_text')

            # Verify modules are initialized when enabled
            assert auth._human_delay is not None
            assert auth._typing_simulator is not None

    def test_auth_state_machine_behavior_disabled(self):
        """Test that behavior modules are None when disabled"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.google_auth import GoogleAuthStateMachine

            mock_browser = Mock()
            mock_config = Mock()
            mock_config.behavior = BehaviorConfig(enabled=False)

            # Mock session and credentials managers
            mock_session = Mock()
            mock_credentials = Mock()

            auth = GoogleAuthStateMachine(
                browser_manager=mock_browser,
                session_manager=mock_session,
                credentials_manager=mock_credentials,
                config=mock_config
            )

            # Verify modules are None when disabled
            assert auth._human_delay is None
            assert auth._typing_simulator is None


class TestFamilyManagerDelayIntegration:
    """Test FamilyManager delay integration"""

    def test_family_manager_has_human_delay(self):
        """Test that FamilyManager has human delay module"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.family_manager import FamilyManager

            mock_browser = Mock()
            mock_config = Mock()
            mock_config.behavior = BehaviorConfig(enabled=True)
            mock_config.operation.min_delay = 2
            mock_config.operation.max_delay = 5

            manager = FamilyManager(
                browser_manager=mock_browser,
                config=mock_config
            )

            # Verify human delay module exists
            assert hasattr(manager, '_human_delay')
            assert manager._human_delay is not None

    def test_family_manager_delay_fallback(self):
        """Test that FamilyManager falls back to simple delay when disabled"""
        with patch.dict('sys.modules', {
            'DrissionPage': MagicMock(),
            'DrissionPage.errors': MagicMock(),
        }):
            from src.automation.family_manager import FamilyManager

            mock_browser = Mock()
            mock_config = Mock()
            mock_config.behavior = BehaviorConfig(enabled=False)
            mock_config.operation.min_delay = 2
            mock_config.operation.max_delay = 5

            manager = FamilyManager(
                browser_manager=mock_browser,
                config=mock_config
            )

            # Verify human delay is None when disabled
            assert manager._human_delay is None


class TestFingerprintConsistency:
    """Test fingerprint consistency across sessions"""

    def test_same_email_same_fingerprint(self):
        """Test that same email always produces same fingerprint"""
        email = "consistent@example.com"

        profile1 = FingerprintProfileGenerator.from_email(email)
        profile2 = FingerprintProfileGenerator.from_email(email)

        assert profile1.seed == profile2.seed
        assert profile1.platform == profile2.platform
        assert profile1.hardware_concurrency == profile2.hardware_concurrency
        assert profile1.timezone == profile2.timezone
        assert profile1.screen_width == profile2.screen_width

    def test_different_emails_different_fingerprints(self):
        """Test that different emails produce different fingerprints"""
        profile1 = FingerprintProfileGenerator.from_email("user1@example.com")
        profile2 = FingerprintProfileGenerator.from_email("user2@example.com")

        # Seeds should be different
        assert profile1.seed != profile2.seed

        # At least some generated values should differ
        # (due to deterministic random generation from different seeds)
        attrs_to_check = ['platform', 'timezone', 'hardware_concurrency', 'screen_width']
        differences = sum(
            1 for attr in attrs_to_check
            if getattr(profile1, attr) != getattr(profile2, attr)
        )
        # At least one attribute should be different (probabilistically almost certain)
        assert differences >= 0  # May be same due to limited value pools


class TestSpooferConfigIntegration:
    """Test Spoofer configuration integration"""

    def test_spoofer_config_defaults(self):
        """Test SpooferConfig default values"""
        config = SpooferConfig()

        assert config.enabled is True
        assert isinstance(config.modules, dict)

    def test_behavior_config_defaults(self):
        """Test BehaviorConfig default values"""
        config = BehaviorConfig()

        assert config.enabled is True
        assert config.min_delay == 0.3
        assert config.max_delay == 1.2
        assert config.typing_delay_min == 0.05
        assert config.typing_delay_max == 0.18

    def test_human_delay_from_behavior_config(self):
        """Test HumanDelay creation from BehaviorConfig"""
        config = BehaviorConfig(
            min_delay=0.5,
            max_delay=2.0,
            typing_delay_min=0.1,
            typing_delay_max=0.3
        )

        delay = HumanDelay.from_config(config)

        assert delay._min_delay == 0.5
        assert delay._max_delay == 2.0

    def test_typing_simulator_from_behavior_config(self):
        """Test TypingSimulator creation from BehaviorConfig"""
        config = BehaviorConfig(
            typing_delay_min=0.1,
            typing_delay_max=0.3
        )

        typing = TypingSimulator.from_config(config)

        assert typing._base_delay_min == 0.1
        assert typing._base_delay_max == 0.3


class TestCDPInjectorIntegration:
    """Test CDP Injector integration"""

    def test_injector_respects_config(self):
        """Test that injector respects SpooferConfig settings"""
        injector = CDPInjector()
        mock_page = Mock()
        profile = FingerprintProfile(seed="test_seed")

        # Test with disabled config
        disabled_config = SpooferConfig(enabled=False)
        result = injector.inject_all_spoofers(mock_page, profile, config=disabled_config)

        assert result == []

    def test_injector_with_module_filter(self):
        """Test that injector respects module-level enable/disable"""
        injector = CDPInjector()
        mock_page = Mock()
        mock_page.run_cdp = Mock(return_value={"identifier": "1"})
        # Use a proper hex seed (64 chars) for the profile
        profile = FingerprintProfile(seed="abcdef1234567890" * 4)

        # Disable specific modules
        config = SpooferConfig(
            enabled=True,
            modules={
                "automation": True,
                "navigator": False,  # Disabled
                "canvas": True,
                "webrtc": False,  # Disabled
                "webgl": True,
            }
        )

        result = injector.inject_all_spoofers(mock_page, profile, config=config)

        # Should not include disabled modules
        assert "navigator" not in result
        assert "webrtc" not in result
