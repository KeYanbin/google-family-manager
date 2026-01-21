"""
Human-like Typing Simulator

This module simulates realistic human typing behavior for login forms.
It varies typing speed, adds occasional pauses, and mimics natural
keystroke patterns.

Usage:
    from src.automation.spoofers.behavior import TypingSimulator

    simulator = TypingSimulator()
    await simulator.type_text(element, "password123")
"""

from __future__ import annotations

import asyncio
import random
import time
from typing import Any, Optional

from ..base import BehaviorSpoofer, FingerprintProfile
from src.utils.config import BehaviorConfig


class TypingSimulator(BehaviorSpoofer):
    """
    Simulates human-like typing patterns for form input.

    Features:
    - Variable inter-key delays
    - Occasional brief pauses (simulating thought)
    - Rhythm variations based on character type
    - Optional typo simulation and correction
    """

    priority: int = 910

    def __init__(
        self,
        base_delay_min: float = 0.05,
        base_delay_max: float = 0.18,
        pause_probability: float = 0.1,
        pause_duration_min: float = 0.2,
        pause_duration_max: float = 0.6,
    ) -> None:
        """
        Initialize typing simulator.

        Args:
            base_delay_min: Minimum per-character delay (seconds).
            base_delay_max: Maximum per-character delay (seconds).
            pause_probability: Probability of a brief pause between characters.
            pause_duration_min: Minimum pause duration (seconds).
            pause_duration_max: Maximum pause duration (seconds).
        """
        self._base_delay_min = base_delay_min
        self._base_delay_max = base_delay_max
        self._pause_probability = pause_probability
        self._pause_duration_min = pause_duration_min
        self._pause_duration_max = pause_duration_max

    def name(self) -> str:
        return "typing_simulator"

    @classmethod
    def from_config(cls, config: BehaviorConfig) -> "TypingSimulator":
        """
        Create a TypingSimulator from BehaviorConfig.

        Args:
            config: BehaviorConfig instance.

        Returns:
            Configured TypingSimulator instance.
        """
        return cls(
            base_delay_min=config.typing_delay_min,
            base_delay_max=config.typing_delay_max,
        )

    def _get_char_delay(self, char: str, prev_char: Optional[str] = None) -> float:
        """
        Calculate delay for a specific character.

        Delays vary based on:
        - Character type (special chars are slower)
        - Character transitions (same hand vs different hand)
        - Random variation
        """
        base = random.uniform(self._base_delay_min, self._base_delay_max)

        # Special characters take slightly longer
        if char in "!@#$%^&*()_+-=[]{}|;':\",./<>?":
            base *= random.uniform(1.1, 1.4)

        # Numbers have slight delay
        elif char.isdigit():
            base *= random.uniform(1.0, 1.2)

        # Capital letters (shift key) add slight delay
        elif char.isupper():
            base *= random.uniform(1.1, 1.3)

        # Spaces are often faster (common key)
        elif char == " ":
            base *= random.uniform(0.7, 0.9)

        # Add Gaussian noise for natural variation
        noise = random.gauss(0, base * 0.1)
        return max(self._base_delay_min * 0.5, base + noise)

    def _should_pause(self) -> bool:
        """Determine if a brief thinking pause should occur."""
        return random.random() < self._pause_probability

    def _get_pause_duration(self) -> float:
        """Get duration for a thinking pause."""
        return random.uniform(self._pause_duration_min, self._pause_duration_max)

    async def type_text(
        self,
        element: Any,
        text: str,
        *,
        clear_first: bool = False,
        use_input_method: str = "input",
    ) -> float:
        """
        Type text into an element with human-like timing.

        Args:
            element: DrissionPage element to type into.
            text: Text to type.
            clear_first: Whether to clear existing content first.
            use_input_method: Method to use for input ("input" or "set").

        Returns:
            Total time spent typing in seconds.
        """
        start_time = time.time()

        if clear_first:
            try:
                element.clear()
                await asyncio.sleep(random.uniform(0.05, 0.15))
            except Exception:
                pass

        prev_char = None
        for i, char in enumerate(text):
            # Calculate and apply inter-key delay
            delay = self._get_char_delay(char, prev_char)
            await asyncio.sleep(delay)

            # Type the character
            try:
                if use_input_method == "input":
                    element.input(char)
                else:
                    # Fallback to setting value incrementally
                    current = element.value or ""
                    element.set.attr("value", current + char)
            except Exception:
                # Fallback: use input method
                element.input(char)

            # Occasional thinking pause
            if self._should_pause() and i < len(text) - 1:
                await asyncio.sleep(self._get_pause_duration())

            prev_char = char

        return time.time() - start_time

    def type_text_sync(
        self,
        element: Any,
        text: str,
        *,
        clear_first: bool = False,
    ) -> float:
        """
        Synchronous version of type_text().

        Args:
            element: DrissionPage element to type into.
            text: Text to type.
            clear_first: Whether to clear existing content first.

        Returns:
            Total time spent typing in seconds.
        """
        start_time = time.time()

        if clear_first:
            try:
                element.clear()
                time.sleep(random.uniform(0.05, 0.15))
            except Exception:
                pass

        prev_char = None
        for i, char in enumerate(text):
            delay = self._get_char_delay(char, prev_char)
            time.sleep(delay)

            try:
                element.input(char)
            except Exception:
                pass

            if self._should_pause() and i < len(text) - 1:
                time.sleep(self._get_pause_duration())

            prev_char = char

        return time.time() - start_time

    async def type_with_validation(
        self,
        element: Any,
        text: str,
        *,
        max_retries: int = 3,
    ) -> bool:
        """
        Type text and verify it was entered correctly.

        Args:
            element: DrissionPage element to type into.
            text: Text to type.
            max_retries: Maximum retry attempts.

        Returns:
            True if text was entered correctly, False otherwise.
        """
        for attempt in range(max_retries):
            # Clear and type
            await self.type_text(element, text, clear_first=True)

            # Brief pause then verify
            await asyncio.sleep(random.uniform(0.1, 0.3))

            try:
                current_value = element.value or element.text or ""
                if current_value == text:
                    return True
            except Exception:
                pass

            # Wait before retry
            if attempt < max_retries - 1:
                await asyncio.sleep(random.uniform(0.3, 0.8))

        return False
