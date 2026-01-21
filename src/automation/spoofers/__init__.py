"""
Spoofers Package

This package provides the anti-detection and behavior-simulation system
("Spoofers") built on top of DrissionPage 4.x.

Core Components:
- BaseSpoofer/BehaviorSpoofer: Abstract base classes for spoofer modules
- FingerprintProfile: Deterministic fingerprint configuration from email seed
- FingerprintProfileGenerator: Complete profile generation utility
- SpooferRegistry: Singleton registry for spoofer module management
- CDPInjector: Unified CDP injection entrypoint

Included Spoofers:
- AutomationSpoofer: Masks automation detection vectors (priority 10)
- ClientHintsSpoofer: Spoofs User-Agent Client Hints API for Google bypass (priority 15)
- NavigatorSpoofer: Patches navigator properties (priority 20)
- CanvasSpoofer: Adds noise to canvas fingerprinting (priority 30)
- WebRTCSpoofer: Prevents WebRTC IP leaks (priority 40)
- WebGLSpoofer: Masks WebGL fingerprinting (priority 50)

Usage:
    from src.automation.spoofers import (
        CDPInjector,
        FingerprintProfileGenerator,
    )

    # Generate profile from email
    profile = FingerprintProfileGenerator.from_email("user@example.com")

    # Inject all enabled spoofers
    injector = CDPInjector()
    injected = injector.inject_all_spoofers(page, profile)
"""

from .base import BaseSpoofer, BehaviorSpoofer, FingerprintProfile
from .injector import CDPInjector
from .registry import SpooferRegistry
from .profile_generator import FingerprintProfileGenerator

# Import spoofer modules to trigger auto-registration
from . import automation_spoofer
from . import client_hints_spoofer  # Priority 15: UACH spoofing for Google detection bypass
from . import navigator_spoofer
from . import canvas_spoofer
from . import webrtc_spoofer
from . import webgl_spoofer

__all__ = [
    # Base classes
    "BaseSpoofer",
    "BehaviorSpoofer",
    "FingerprintProfile",
    # Core components
    "CDPInjector",
    "SpooferRegistry",
    "FingerprintProfileGenerator",
]
