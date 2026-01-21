"""
Human-like Delay Module

This module provides realistic delay patterns to simulate human behavior
during the login process. Random delays help avoid detection of automated
timing patterns.

Usage:
    from src.automation.spoofers.behavior import HumanDelay

    delay = HumanDelay(min_delay=0.5, max_delay=2.0)
    await delay.wait()  # Random delay between 0.5-2.0 seconds
    await delay.short_pause()  # Quick micro-pause
    await delay.thinking_pause()  # Longer "thinking" delay
"""

from __future__ import annotations

import asyncio
import random
from typing import Optional

from ..base import BehaviorSpoofer, FingerprintProfile
from src.utils.config import BehaviorConfig


class HumanDelay(BehaviorSpoofer):
    """
    Provides human-like random delays for login automation.

    This behavior spoofer adds realistic timing variations to automated
    actions, making the automation less detectable.
    """

    priority: int = 900  # Behavior spoofers run later

    def __init__(
        self,
        min_delay: float = 0.3,
        max_delay: float = 1.2,
        micro_min: float = 0.05,
        micro_max: float = 0.15,
    ) -> None:
        """
        Initialize delay parameters.

        Args:
            min_delay: Minimum delay for standard waits (seconds).
            max_delay: Maximum delay for standard waits (seconds).
            micro_min: Minimum micro-pause duration (seconds).
            micro_max: Maximum micro-pause duration (seconds).
        """
        self._min_delay = min_delay
        self._max_delay = max_delay
        self._micro_min = micro_min
        self._micro_max = micro_max

    def name(self) -> str:
        return "human_delay"

    @classmethod
    def from_config(cls, config: BehaviorConfig) -> "HumanDelay":
        """
        Create a HumanDelay instance from BehaviorConfig.

        Args:
            config: BehaviorConfig instance.

        Returns:
            Configured HumanDelay instance.
        """
        return cls(
            min_delay=config.min_delay,
            max_delay=config.max_delay,
            micro_min=config.typing_delay_min,
            micro_max=config.typing_delay_max,
        )

    def _random_delay(self, min_val: float, max_val: float) -> float:
        """Generate a random delay with slight Gaussian distribution."""
        # Use a truncated Gaussian for more natural variation
        mean = (min_val + max_val) / 2
        std = (max_val - min_val) / 4

        delay = random.gauss(mean, std)
        return max(min_val, min(max_val, delay))

    async def wait(self, multiplier: float = 1.0) -> float:
        """
        Wait for a random duration within the configured range.

        Args:
            multiplier: Scale factor for the delay (e.g., 0.5 for shorter, 2.0 for longer).

        Returns:
            The actual delay duration in seconds.
        """
        delay = self._random_delay(self._min_delay, self._max_delay) * multiplier
        await asyncio.sleep(delay)
        return delay

    def wait_sync(self, multiplier: float = 1.0) -> float:
        """
        Synchronous version of wait().

        Args:
            multiplier: Scale factor for the delay.

        Returns:
            The actual delay duration in seconds.
        """
        import time

        delay = self._random_delay(self._min_delay, self._max_delay) * multiplier
        time.sleep(delay)
        return delay

    async def short_pause(self) -> float:
        """
        Execute a brief micro-pause.

        Useful between rapid actions like clicking and typing.

        Returns:
            The actual delay duration in seconds.
        """
        delay = self._random_delay(self._micro_min, self._micro_max)
        await asyncio.sleep(delay)
        return delay

    def short_pause_sync(self) -> float:
        """Synchronous version of short_pause()."""
        import time

        delay = self._random_delay(self._micro_min, self._micro_max)
        time.sleep(delay)
        return delay

    async def thinking_pause(self) -> float:
        """
        Execute a longer pause simulating user thinking.

        Useful before entering passwords or making decisions.

        Returns:
            The actual delay duration in seconds.
        """
        # Thinking pauses are 1.5-3x normal delays
        delay = self._random_delay(
            self._max_delay * 1.5,
            self._max_delay * 3.0
        )
        await asyncio.sleep(delay)
        return delay

    def thinking_pause_sync(self) -> float:
        """Synchronous version of thinking_pause()."""
        import time

        delay = self._random_delay(
            self._max_delay * 1.5,
            self._max_delay * 3.0
        )
        time.sleep(delay)
        return delay

    async def typing_delay(self) -> float:
        """
        Execute a per-character typing delay.

        Returns:
            The actual delay duration in seconds.
        """
        delay = self._random_delay(self._micro_min, self._micro_max)
        await asyncio.sleep(delay)
        return delay

    def typing_delay_sync(self) -> float:
        """Synchronous version of typing_delay()."""
        import time

        delay = self._random_delay(self._micro_min, self._micro_max)
        time.sleep(delay)
        return delay
