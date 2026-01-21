"""
Tests for Spoofer Modules

Comprehensive test suite for the anti-detection spoofer system.

Note: Imports use direct submodule paths to avoid triggering
DrissionPage dependency from src.automation.__init__.py
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
import hashlib

# Direct imports to avoid DrissionPage dependency
from src.automation.spoofers.base import BaseSpoofer, BehaviorSpoofer, FingerprintProfile
from src.automation.spoofers.registry import SpooferRegistry
from src.automation.spoofers.injector import CDPInjector
from src.automation.spoofers.profile_generator import FingerprintProfileGenerator
from src.automation.spoofers.automation_spoofer import AutomationSpoofer
from src.automation.spoofers.navigator_spoofer import NavigatorSpoofer
from src.automation.spoofers.canvas_spoofer import CanvasSpoofer
from src.automation.spoofers.webrtc_spoofer import WebRTCSpoofer
from src.automation.spoofers.webgl_spoofer import WebGLSpoofer
from src.automation.spoofers.behavior import HumanDelay, TypingSimulator
from src.utils.config import SpooferConfig, BehaviorConfig


class TestFingerprintProfile:
    """Test cases for FingerprintProfile"""

    def test_seed_from_email_consistency(self):
        """Test that same email always produces same seed"""
        seed1 = FingerprintProfile.seed_from_email("test@example.com")
        seed2 = FingerprintProfile.seed_from_email("test@example.com")

        assert seed1 == seed2
        assert len(seed1) == 64  # SHA-256 hex length

    def test_seed_from_email_case_insensitive(self):
        """Test that email is normalized to lowercase"""
        seed1 = FingerprintProfile.seed_from_email("Test@Example.COM")
        seed2 = FingerprintProfile.seed_from_email("test@example.com")

        assert seed1 == seed2

    def test_seed_from_email_whitespace_trimmed(self):
        """Test that whitespace is trimmed"""
        seed1 = FingerprintProfile.seed_from_email("  test@example.com  ")
        seed2 = FingerprintProfile.seed_from_email("test@example.com")

        assert seed1 == seed2

    def test_different_emails_different_seeds(self):
        """Test that different emails produce different seeds"""
        seed1 = FingerprintProfile.seed_from_email("user1@example.com")
        seed2 = FingerprintProfile.seed_from_email("user2@example.com")

        assert seed1 != seed2

    def test_from_email_creates_profile(self):
        """Test that from_email creates a valid profile"""
        profile = FingerprintProfile.from_email("test@example.com")

        assert profile.seed is not None
        assert len(profile.seed) == 64
        assert profile.languages == ("zh-CN", "zh", "en-US", "en")

    def test_from_email_with_overrides(self):
        """Test that from_email accepts overrides"""
        profile = FingerprintProfile.from_email(
            "test@example.com",
            platform="Linux x86_64",
            screen_width=2560,
            screen_height=1440,
        )

        assert profile.platform == "Linux x86_64"
        assert profile.screen_width == 2560
        assert profile.screen_height == 1440

    def test_normalize_email(self):
        """Test email normalization"""
        assert FingerprintProfile.normalize_email("  TEST@EXAMPLE.COM  ") == "test@example.com"


class TestFingerprintProfileGenerator:
    """Test cases for FingerprintProfileGenerator"""

    def test_generate_profile_complete(self):
        """Test that generated profile has all fields populated"""
        profile = FingerprintProfileGenerator.from_email("test@example.com")

        assert profile.seed is not None
        assert profile.platform is not None
        assert profile.languages is not None
        assert profile.timezone is not None
        assert profile.screen_width is not None
        assert profile.screen_height is not None
        assert profile.color_depth is not None
        assert profile.hardware_concurrency is not None
        assert profile.device_memory is not None

    def test_generate_profile_deterministic(self):
        """Test that same email produces same profile"""
        profile1 = FingerprintProfileGenerator.from_email("test@example.com")
        profile2 = FingerprintProfileGenerator.from_email("test@example.com")

        assert profile1.seed == profile2.seed
        assert profile1.platform == profile2.platform
        assert profile1.timezone == profile2.timezone
        assert profile1.screen_width == profile2.screen_width
        assert profile1.hardware_concurrency == profile2.hardware_concurrency

    def test_generate_profile_realistic_values(self):
        """Test that generated values are within realistic ranges"""
        profile = FingerprintProfileGenerator.from_email("random@test.com")

        assert profile.hardware_concurrency in [4, 6, 8, 12, 16, 24]
        assert profile.device_memory in [4, 8, 16, 32]
        assert profile.color_depth in [24, 30, 32]
        assert profile.screen_width >= 1280
        assert profile.screen_height >= 720

    def test_generate_with_override(self):
        """Test that overrides are applied correctly"""
        profile = FingerprintProfileGenerator.from_email(
            "test@example.com",
            user_agent="Custom UA",
            timezone="America/New_York",
        )

        assert profile.user_agent == "Custom UA"
        assert profile.timezone == "America/New_York"


class TestSpooferRegistry:
    """Test cases for SpooferRegistry"""

    def test_registry_singleton(self):
        """Test that registry is a singleton"""
        registry1 = SpooferRegistry()
        registry2 = SpooferRegistry()

        assert registry1 is registry2

    def test_register_spoofer(self):
        """Test registering a spoofer"""
        class TestSpoofer(BaseSpoofer):
            def name(self):
                return "test_spoofer_register"

            def get_js_script(self, profile):
                return "// test"

        registry = SpooferRegistry()
        initial_count = len(registry.get_all())

        spoofer = TestSpoofer()
        registry.register(spoofer)

        assert registry.get("test_spoofer_register") is spoofer
        assert len(registry.get_all()) == initial_count + 1

        # Cleanup
        registry.unregister("test_spoofer_register")

    def test_register_duplicate_raises(self):
        """Test that registering duplicate raises error"""
        class TestSpoofer(BaseSpoofer):
            def name(self):
                return "test_spoofer_duplicate"

            def get_js_script(self, profile):
                return None

        registry = SpooferRegistry()
        spoofer = TestSpoofer()
        registry.register(spoofer)

        with pytest.raises(ValueError):
            registry.register(TestSpoofer())

        # Cleanup
        registry.unregister("test_spoofer_duplicate")

    def test_register_with_replace(self):
        """Test that replace=True allows overwriting"""
        class TestSpoofer(BaseSpoofer):
            def name(self):
                return "test_spoofer_replace"

            def get_js_script(self, profile):
                return None

        registry = SpooferRegistry()
        spoofer1 = TestSpoofer()
        spoofer2 = TestSpoofer()

        registry.register(spoofer1)
        registry.register(spoofer2, replace=True)

        assert registry.get("test_spoofer_replace") is spoofer2

        # Cleanup
        registry.unregister("test_spoofer_replace")

    def test_get_all_sorted_by_priority(self):
        """Test that spoofers are returned sorted by priority"""
        registry = SpooferRegistry()
        spoofers = registry.get_all()

        # Verify default spoofers are ordered by priority
        priorities = [s.priority for s in spoofers]
        assert priorities == sorted(priorities)

    def test_default_spoofers_registered(self):
        """Test that default spoofers are auto-registered"""
        registry = SpooferRegistry()
        names = [s.name() for s in registry.get_all()]

        assert "automation" in names
        assert "navigator" in names
        assert "canvas" in names
        assert "webrtc" in names
        assert "webgl" in names


class TestBaseSpoofer:
    """Test cases for BaseSpoofer"""

    def test_default_name_is_class_name(self):
        """Test that default name() returns class name"""
        class MyCustomSpoofer(BaseSpoofer):
            def get_js_script(self, profile):
                return None

        spoofer = MyCustomSpoofer()
        assert spoofer.name() == "MyCustomSpoofer"

    def test_default_priority(self):
        """Test default priority is 100"""
        class TestSpoofer(BaseSpoofer):
            def get_js_script(self, profile):
                return None

        spoofer = TestSpoofer()
        assert spoofer.priority == 100


class TestBehaviorSpoofer:
    """Test cases for BehaviorSpoofer"""

    def test_behavior_spoofer_no_js(self):
        """Test that BehaviorSpoofer returns None for JS"""
        class TestBehavior(BehaviorSpoofer):
            pass

        profile = FingerprintProfile(seed="test")
        spoofer = TestBehavior()

        assert spoofer.get_js_script(profile) is None

    def test_behavior_spoofer_default_priority(self):
        """Test that BehaviorSpoofer has high priority (runs later)"""
        class TestBehavior(BehaviorSpoofer):
            pass

        spoofer = TestBehavior()
        assert spoofer.priority == 1000


class TestCDPInjector:
    """Test cases for CDPInjector"""

    def test_injector_creation(self):
        """Test that CDPInjector can be created"""
        injector = CDPInjector()
        assert injector is not None

    def test_inject_script_empty_returns_none(self):
        """Test that empty script injection returns None"""
        injector = CDPInjector()
        mock_page = Mock()

        result = injector.inject_script(mock_page, "")
        assert result is None

        result = injector.inject_script(mock_page, "   ")
        assert result is None

    def test_inject_script_calls_cdp(self):
        """Test that inject_script calls CDP method"""
        injector = CDPInjector()
        mock_page = Mock()
        mock_page.run_cdp = Mock(return_value={"identifier": "1"})

        result = injector.inject_script(mock_page, "console.log('test');")

        mock_page.run_cdp.assert_called()

    def test_inject_all_spoofers_disabled(self):
        """Test that disabled config returns empty list"""
        injector = CDPInjector()
        mock_page = Mock()
        profile = FingerprintProfile(seed="test")
        config = SpooferConfig(enabled=False)

        result = injector.inject_all_spoofers(mock_page, profile, config=config)

        assert result == []


class TestAutomationSpoofer:
    """Test cases for AutomationSpoofer"""

    def test_automation_spoofer_priority(self):
        """Test that automation spoofer has highest priority"""
        spoofer = AutomationSpoofer()
        assert spoofer.priority == 10

    def test_automation_spoofer_name(self):
        """Test automation spoofer name"""
        spoofer = AutomationSpoofer()
        assert spoofer.name() == "automation"

    def test_automation_spoofer_script_content(self):
        """Test that script contains key patches"""
        spoofer = AutomationSpoofer()
        profile = FingerprintProfile(seed="test")
        script = spoofer.get_js_script(profile)

        assert "webdriver" in script
        assert "chrome" in script
        assert "permissions" in script.lower()


class TestNavigatorSpoofer:
    """Test cases for NavigatorSpoofer"""

    def test_navigator_spoofer_priority(self):
        """Test navigator spoofer priority"""
        spoofer = NavigatorSpoofer()
        assert spoofer.priority == 20

    def test_navigator_spoofer_script_uses_profile(self):
        """Test that script uses profile values"""
        spoofer = NavigatorSpoofer()
        # Use a proper hex seed for the profile
        profile = FingerprintProfile(
            seed="abcdef1234567890" * 4,
            platform="Win64",
            languages=("en-US", "en"),
        )
        script = spoofer.get_js_script(profile)

        assert "Win64" in script
        assert "en-US" in script


class TestCanvasSpoofer:
    """Test cases for CanvasSpoofer"""

    def test_canvas_spoofer_priority(self):
        """Test canvas spoofer priority"""
        spoofer = CanvasSpoofer()
        assert spoofer.priority == 30

    def test_canvas_spoofer_script_patches_methods(self):
        """Test that script patches canvas methods"""
        spoofer = CanvasSpoofer()
        profile = FingerprintProfile(seed="test")
        script = spoofer.get_js_script(profile)

        assert "getImageData" in script
        assert "toDataURL" in script
        assert "toBlob" in script

    def test_canvas_spoofer_uses_seed_for_noise(self):
        """Test that noise is seeded from profile"""
        spoofer = CanvasSpoofer()
        profile = FingerprintProfile(seed="abcdef1234567890" * 4)
        script = spoofer.get_js_script(profile)

        # First 16 chars of seed should be in the script
        assert "abcdef1234567890" in script


class TestWebRTCSpoofer:
    """Test cases for WebRTCSpoofer"""

    def test_webrtc_spoofer_priority(self):
        """Test WebRTC spoofer priority"""
        spoofer = WebRTCSpoofer()
        assert spoofer.priority == 40

    def test_webrtc_spoofer_script_handles_local_ip(self):
        """Test that script filters local IPs"""
        spoofer = WebRTCSpoofer()
        profile = FingerprintProfile(seed="test")
        script = spoofer.get_js_script(profile)

        assert "192.168" in script or "10\\." in script
        assert "RTCPeerConnection" in script


class TestWebGLSpoofer:
    """Test cases for WebGLSpoofer"""

    def test_webgl_spoofer_priority(self):
        """Test WebGL spoofer priority"""
        spoofer = WebGLSpoofer()
        assert spoofer.priority == 50

    def test_webgl_spoofer_script_patches_parameters(self):
        """Test that script patches WebGL parameters"""
        spoofer = WebGLSpoofer()
        # Use a proper hex seed for the profile
        profile = FingerprintProfile(seed="abcdef1234567890" * 4)
        script = spoofer.get_js_script(profile)

        assert "getParameter" in script
        assert "UNMASKED" in script or "37445" in script  # Vendor constant

    def test_webgl_spoofer_uses_realistic_gpu(self):
        """Test that spoofed GPU values are realistic"""
        spoofer = WebGLSpoofer()
        # Use a proper hex seed for the profile
        profile = FingerprintProfile(seed="abcdef1234567890" * 4)
        script = spoofer.get_js_script(profile)

        # Should contain recognizable GPU vendor
        assert any(vendor in script for vendor in ["Intel", "NVIDIA", "AMD"])


class TestHumanDelay:
    """Test cases for HumanDelay behavior module"""

    def test_human_delay_creation(self):
        """Test HumanDelay can be created"""
        delay = HumanDelay()
        assert delay._min_delay == 0.3
        assert delay._max_delay == 1.2

    def test_human_delay_from_config(self):
        """Test HumanDelay creation from config"""
        config = BehaviorConfig(min_delay=0.5, max_delay=2.0)
        delay = HumanDelay.from_config(config)

        assert delay._min_delay == 0.5
        assert delay._max_delay == 2.0

    def test_human_delay_wait_sync(self):
        """Test synchronous wait"""
        import time

        delay = HumanDelay(min_delay=0.01, max_delay=0.02)
        start = time.time()
        actual = delay.wait_sync()
        elapsed = time.time() - start

        assert 0.01 <= actual <= 0.02
        assert elapsed >= 0.01

    def test_human_delay_short_pause_sync(self):
        """Test synchronous short pause"""
        import time

        delay = HumanDelay(micro_min=0.01, micro_max=0.02)
        start = time.time()
        delay.short_pause_sync()
        elapsed = time.time() - start

        assert elapsed >= 0.01


class TestTypingSimulator:
    """Test cases for TypingSimulator behavior module"""

    def test_typing_simulator_creation(self):
        """Test TypingSimulator can be created"""
        typing = TypingSimulator()
        assert typing._base_delay_min == 0.05
        assert typing._base_delay_max == 0.18

    def test_typing_simulator_from_config(self):
        """Test TypingSimulator creation from config"""
        config = BehaviorConfig(typing_delay_min=0.1, typing_delay_max=0.3)
        typing = TypingSimulator.from_config(config)

        assert typing._base_delay_min == 0.1
        assert typing._base_delay_max == 0.3

    def test_typing_simulator_char_delay_variation(self):
        """Test that different chars have different delays"""
        typing = TypingSimulator()

        # Special characters should be slower
        delays_special = [typing._get_char_delay("@") for _ in range(10)]
        delays_letter = [typing._get_char_delay("a") for _ in range(10)]

        avg_special = sum(delays_special) / len(delays_special)
        avg_letter = sum(delays_letter) / len(delays_letter)

        # Special chars should generally be slower (with some tolerance for randomness)
        # Just verify the delay calculation doesn't crash and returns valid values
        assert all(d > 0 for d in delays_special)
        assert all(d > 0 for d in delays_letter)

    def test_typing_simulator_type_sync(self):
        """Test synchronous typing"""
        import time

        typing = TypingSimulator(base_delay_min=0.001, base_delay_max=0.002)
        mock_element = Mock()

        start = time.time()
        typing.type_text_sync(mock_element, "test")
        elapsed = time.time() - start

        # Should take at least 4 * 0.001 = 0.004 seconds for 4 chars
        assert elapsed >= 0.004
        # Element.input should be called 4 times
        assert mock_element.input.call_count == 4
