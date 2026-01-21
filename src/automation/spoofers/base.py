"""
Spoofer Base Interfaces

This module defines the Phase 1 contract for "Spoofer" modules.

Two categories are supported:
1) JavaScript-based fingerprint spoofers:
   - Provide a JS script for early injection via CDP
   - Used to patch detectable browser APIs (Navigator, WebGL, etc.)
2) Behavior spoofers:
   - Do NOT inject JavaScript
   - Implement Python-side timing/interaction hooks to mimic user behavior
   - Phase 1 exposes the hook surface but does not implement specific behaviors

Key concepts:
- priority: lower values run earlier (injection order matters).
- pre_navigation: a hook invoked before starting navigation in a login flow.
  This is the appropriate time to prepare internal state and/or perform any
  page-side setup that must happen before page.get(...).
- FingerprintProfile: a container for deterministic fingerprint parameters.
  The agreed persistence strategy is "seed derived from email hash"; Phase 1
  provides stable seed generation helpers without doing any disk persistence.
"""

from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional, Tuple


@dataclass
class FingerprintProfile:
    """
    Fingerprint profile used by spoofers to generate deterministic overrides.

    Attributes:
        seed: A stable seed used to derive deterministic fingerprint values.
            Phase 1 decision: generated from an email hash for persistence.
        user_agent: Optional explicit user agent override.
        platform: Optional platform override (e.g. "Win32", "Linux x86_64").
        languages: Preferred languages list (Navigator.languages).
        timezone: Optional IANA timezone string (e.g. "Asia/Shanghai").
        screen_width: Optional screen width override.
        screen_height: Optional screen height override.
        color_depth: Optional screen.colorDepth override.
        hardware_concurrency: Optional navigator.hardwareConcurrency override.
        device_memory: Optional navigator.deviceMemory override (GB).
    """

    seed: str
    user_agent: Optional[str] = None
    platform: Optional[str] = None
    languages: Tuple[str, ...] = ("zh-CN", "zh", "en-US", "en")
    timezone: Optional[str] = None
    screen_width: Optional[int] = None
    screen_height: Optional[int] = None
    color_depth: Optional[int] = None
    hardware_concurrency: Optional[int] = None
    device_memory: Optional[int] = None

    @staticmethod
    def normalize_email(email: str) -> str:
        """
        Normalize email before hashing to ensure stable seeds.

        This normalization is intentionally conservative:
        - Trim whitespace
        - Lowercase

        Note:
            Provider-specific normalization (e.g., Gmail dot/plus handling) is
            NOT performed in Phase 1 to avoid surprising collisions.
        """

        return email.strip().lower()

    @classmethod
    def seed_from_email(cls, email: str) -> str:
        """
        Generate a deterministic seed from an email address.

        Phase 1 decision: fingerprint persistence is based on an email hash.

        Args:
            email: The user's email address.

        Returns:
            A hex-encoded SHA-256 hash string.
        """

        normalized = cls.normalize_email(email)
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    @classmethod
    def from_email(cls, email: str, **overrides: Any) -> "FingerprintProfile":
        """
        Create a FingerprintProfile using the Phase 1 email-hash seed strategy.

        Args:
            email: The user's email address.
            overrides: Any FingerprintProfile field overrides.

        Returns:
            FingerprintProfile instance.
        """

        seed = cls.seed_from_email(email)
        return cls(seed=seed, **overrides)


class BaseSpoofer(ABC):
    """
    Abstract base class for all Spoofer modules.

    Contract:
    - name(): stable module identifier used by per-module configuration toggles.
    - priority: injection/execution ordering (lower runs earlier).
    - pre_navigation(): lifecycle hook invoked before starting navigation.
    - get_js_script(): JS script to inject via CDP, or None for no injection.

    Notes:
        The injector treats the returned script as "source" for
        Page.addScriptToEvaluateOnNewDocument, so it should be a full program
        (not just an expression).
    """

    priority: int = 100

    def name(self) -> str:
        """
        Return the spoofer's configuration name.

        Default is the class name; override if you need a stable name across
        refactors (recommended once the API is public/stable).
        """

        return self.__class__.__name__

    def pre_navigation(self, page: Any, profile: FingerprintProfile, config: Any | None = None) -> None:
        """
        Hook invoked before navigation begins in the login flow.

        Args:
            page: A DrissionPage ChromiumPage-like object (kept as Any in Phase 1).
            profile: Fingerprint profile for deterministic behavior.
            config: Optional spoofer/behavior config container.
        """

        return None

    @abstractmethod
    def get_js_script(self, profile: FingerprintProfile) -> Optional[str]:
        """
        Return the JavaScript to inject via CDP.

        Args:
            profile: Fingerprint profile for deterministic values.

        Returns:
            A JS program string, or None if this spoofer does not inject JS.
        """

        raise NotImplementedError


class BehaviorSpoofer(BaseSpoofer):
    """
    Base class for behavior simulation spoofers (no JS injection).

    Behavior spoofers are intended to mimic human behavior during the login
    process (e.g., realistic delays, typing cadence, mouse movements).

    Phase 1: this class only defines the "no JS injection" policy. Concrete
    behavior spoofers should implement their logic in pre_navigation() and/or
    additional hooks introduced in later phases.
    """

    priority: int = 1000

    def get_js_script(self, profile: FingerprintProfile) -> Optional[str]:
        return None
