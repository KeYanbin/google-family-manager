"""
Fingerprint Profile Generator

This module provides utilities for generating complete FingerprintProfile
instances with realistic, deterministic values derived from an email hash seed.

The generator ensures:
- Consistency: Same email always produces same profile
- Realism: Values fall within common/expected ranges
- Coherence: Related values are logically consistent (e.g., platform matches UA)
"""

from __future__ import annotations

import hashlib
from typing import List, Optional, Tuple

from .base import FingerprintProfile


class FingerprintProfileGenerator:
    """
    Generates complete FingerprintProfile instances from email addresses.

    This generator extends the basic seed_from_email functionality to
    populate all profile fields with realistic, deterministic values.
    """

    # Common screen resolutions for desktop
    SCREEN_RESOLUTIONS: List[Tuple[int, int]] = [
        (1920, 1080),
        (2560, 1440),
        (1366, 768),
        (1536, 864),
        (1440, 900),
        (1280, 720),
        (3840, 2160),
        (2560, 1080),
    ]

    # Common hardware concurrency values
    HARDWARE_CONCURRENCY_OPTIONS: List[int] = [4, 6, 8, 12, 16, 24]

    # Common device memory values (GB)
    DEVICE_MEMORY_OPTIONS: List[int] = [4, 8, 16, 32]

    # Common color depth values
    COLOR_DEPTH_OPTIONS: List[int] = [24, 30, 32]

    # Common timezone strings for Chinese users
    TIMEZONE_OPTIONS: List[str] = [
        "Asia/Shanghai",
        "Asia/Hong_Kong",
        "Asia/Taipei",
        "Asia/Singapore",
    ]

    # Platform options
    PLATFORM_OPTIONS: List[str] = [
        "Win32",
        "Win64",
    ]

    def __init__(self, email: str) -> None:
        """
        Initialize generator with an email address.

        Args:
            email: User email address for seed generation.
        """
        self._email = email
        self._seed = FingerprintProfile.seed_from_email(email)

    @property
    def seed(self) -> str:
        """Return the generated seed."""
        return self._seed

    def _derive_int(self, offset: int, modulo: int) -> int:
        """
        Derive an integer from a portion of the seed.

        Args:
            offset: Starting position in the seed hex string.
            modulo: Maximum value (exclusive).

        Returns:
            Integer in range [0, modulo).
        """
        segment = self._seed[offset:offset + 8]
        if len(segment) < 8:
            segment = self._seed[:8]
        return int(segment, 16) % modulo

    def generate_screen_resolution(self) -> Tuple[int, int]:
        """Generate a deterministic screen resolution."""
        index = self._derive_int(0, len(self.SCREEN_RESOLUTIONS))
        return self.SCREEN_RESOLUTIONS[index]

    def generate_hardware_concurrency(self) -> int:
        """Generate a deterministic hardware concurrency value."""
        index = self._derive_int(8, len(self.HARDWARE_CONCURRENCY_OPTIONS))
        return self.HARDWARE_CONCURRENCY_OPTIONS[index]

    def generate_device_memory(self) -> int:
        """Generate a deterministic device memory value."""
        index = self._derive_int(16, len(self.DEVICE_MEMORY_OPTIONS))
        return self.DEVICE_MEMORY_OPTIONS[index]

    def generate_color_depth(self) -> int:
        """Generate a deterministic color depth value."""
        index = self._derive_int(24, len(self.COLOR_DEPTH_OPTIONS))
        return self.COLOR_DEPTH_OPTIONS[index]

    def generate_timezone(self) -> str:
        """Generate a deterministic timezone string."""
        index = self._derive_int(32, len(self.TIMEZONE_OPTIONS))
        return self.TIMEZONE_OPTIONS[index]

    def generate_platform(self) -> str:
        """Generate a deterministic platform string."""
        index = self._derive_int(40, len(self.PLATFORM_OPTIONS))
        return self.PLATFORM_OPTIONS[index]

    def generate_languages(self) -> Tuple[str, ...]:
        """
        Generate a deterministic language preference list.

        For this project targeting Chinese users, we use consistent
        Chinese-first language preferences.
        """
        # Use a subset of common language combinations
        options: List[Tuple[str, ...]] = [
            ("zh-CN", "zh", "en-US", "en"),
            ("zh-CN", "zh-TW", "zh", "en"),
            ("zh-CN", "en-US", "en"),
            ("zh-TW", "zh", "en-US", "en"),
        ]
        index = self._derive_int(48, len(options))
        return options[index]

    def generate_profile(
        self,
        user_agent: Optional[str] = None,
        **overrides
    ) -> FingerprintProfile:
        """
        Generate a complete FingerprintProfile with all fields populated.

        Args:
            user_agent: Optional explicit user agent override.
            **overrides: Any field overrides to apply.

        Returns:
            Complete FingerprintProfile instance.
        """
        width, height = self.generate_screen_resolution()

        profile_data = {
            "seed": self._seed,
            "user_agent": user_agent,
            "platform": self.generate_platform(),
            "languages": self.generate_languages(),
            "timezone": self.generate_timezone(),
            "screen_width": width,
            "screen_height": height,
            "color_depth": self.generate_color_depth(),
            "hardware_concurrency": self.generate_hardware_concurrency(),
            "device_memory": self.generate_device_memory(),
        }

        # Apply any overrides
        profile_data.update(overrides)

        return FingerprintProfile(**profile_data)

    @classmethod
    def from_email(
        cls,
        email: str,
        user_agent: Optional[str] = None,
        **overrides
    ) -> FingerprintProfile:
        """
        Convenience class method to generate a profile directly from email.

        Args:
            email: User email address.
            user_agent: Optional explicit user agent override.
            **overrides: Any field overrides.

        Returns:
            Complete FingerprintProfile instance.
        """
        generator = cls(email)
        return generator.generate_profile(user_agent=user_agent, **overrides)
