"""
Behavior Simulation Package

This package provides human-like behavior simulation modules for the login
automation process. These modules help reduce detection by adding realistic
timing and interaction patterns.

Modules:
- HumanDelay: Random delays between actions
- TypingSimulator: Human-like typing patterns

Note: Per the project decision, behavior simulation is scoped to the login
flow only (not applied to all browser interactions).

Usage:
    from src.automation.spoofers.behavior import HumanDelay, TypingSimulator
    from src.utils.config import Config

    config = Config.get_instance().behavior

    delay = HumanDelay.from_config(config)
    typing = TypingSimulator.from_config(config)

    # Use in login flow
    await delay.wait()  # Random pause
    await typing.type_text(email_input, "user@example.com")
    await delay.thinking_pause()  # Simulate thinking before password
    await typing.type_text(password_input, "password123")
"""

from .delay import HumanDelay
from .typing import TypingSimulator

__all__ = [
    "HumanDelay",
    "TypingSimulator",
]
