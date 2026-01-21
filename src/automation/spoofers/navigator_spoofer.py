"""
Navigator Properties Spoofer

This spoofer patches navigator properties to provide consistent fingerprint
values derived from the FingerprintProfile seed.

Properties addressed:
- navigator.userAgent
- navigator.platform
- navigator.languages
- navigator.hardwareConcurrency
- navigator.deviceMemory
- navigator.maxTouchPoints

Priority: 20 (runs after automation spoofer establishes baseline)
"""

from __future__ import annotations

import json
from typing import Optional

from .base import BaseSpoofer, FingerprintProfile
from .registry import SpooferRegistry


class NavigatorSpoofer(BaseSpoofer):
    """
    Patches navigator properties for fingerprint consistency.

    Uses FingerprintProfile values to generate deterministic overrides
    that remain stable across sessions for the same email/seed.
    """

    priority: int = 20

    def name(self) -> str:
        return "navigator"

    def _derive_hardware_concurrency(self, profile: FingerprintProfile) -> int:
        """Derive hardware concurrency from seed if not explicitly set."""
        if profile.hardware_concurrency is not None:
            return profile.hardware_concurrency

        # Use seed to pick a reasonable value (4, 6, 8, 12, 16)
        seed_int = int(profile.seed[:8], 16)
        options = [4, 6, 8, 12, 16]
        return options[seed_int % len(options)]

    def _derive_device_memory(self, profile: FingerprintProfile) -> int:
        """Derive device memory from seed if not explicitly set."""
        if profile.device_memory is not None:
            return profile.device_memory

        # Use seed to pick a reasonable value (4, 8, 16, 32)
        seed_int = int(profile.seed[8:16], 16)
        options = [4, 8, 16, 32]
        return options[seed_int % len(options)]

    def _derive_max_touch_points(self, profile: FingerprintProfile) -> int:
        """Derive maxTouchPoints - typically 0 for desktop."""
        # Desktop browsers typically have 0 touch points
        # Could be extended based on platform detection
        return 0

    def get_js_script(self, profile: FingerprintProfile) -> Optional[str]:
        """
        Return JS that patches navigator properties.

        Values are derived from the FingerprintProfile for consistency.
        """

        # Prepare values
        languages = json.dumps(list(profile.languages))
        hardware_concurrency = self._derive_hardware_concurrency(profile)
        device_memory = self._derive_device_memory(profile)
        max_touch_points = self._derive_max_touch_points(profile)

        # Platform default based on common Windows setup
        platform = profile.platform or "Win32"

        # User agent - keep browser's default if not specified
        user_agent_override = ""
        if profile.user_agent:
            user_agent_override = f"""
        Object.defineProperty(navigator, 'userAgent', {{
            get: () => {json.dumps(profile.user_agent)},
            configurable: true
        }});
"""

        return f"""
(function() {{
    'use strict';

    const config = {{
        languages: {languages},
        platform: {json.dumps(platform)},
        hardwareConcurrency: {hardware_concurrency},
        deviceMemory: {device_memory},
        maxTouchPoints: {max_touch_points}
    }};

    // Override navigator.languages
    try {{
        Object.defineProperty(navigator, 'languages', {{
            get: () => Object.freeze([...config.languages]),
            configurable: true
        }});
    }} catch (e) {{}}

    // Override navigator.language (first language in list)
    try {{
        Object.defineProperty(navigator, 'language', {{
            get: () => config.languages[0],
            configurable: true
        }});
    }} catch (e) {{}}

    // Override navigator.platform
    try {{
        Object.defineProperty(navigator, 'platform', {{
            get: () => config.platform,
            configurable: true
        }});
    }} catch (e) {{}}

    // Override navigator.hardwareConcurrency
    try {{
        Object.defineProperty(navigator, 'hardwareConcurrency', {{
            get: () => config.hardwareConcurrency,
            configurable: true
        }});
    }} catch (e) {{}}

    // Override navigator.deviceMemory
    try {{
        Object.defineProperty(navigator, 'deviceMemory', {{
            get: () => config.deviceMemory,
            configurable: true
        }});
    }} catch (e) {{}}

    // Override navigator.maxTouchPoints
    try {{
        Object.defineProperty(navigator, 'maxTouchPoints', {{
            get: () => config.maxTouchPoints,
            configurable: true
        }});
    }} catch (e) {{}}

    // Override userAgent if specified
    {user_agent_override}

    // Ensure vendor is consistent with Chrome
    try {{
        Object.defineProperty(navigator, 'vendor', {{
            get: () => 'Google Inc.',
            configurable: true
        }});
    }} catch (e) {{}}

    // Ensure appVersion is consistent
    try {{
        const ua = navigator.userAgent;
        const appVersion = ua.replace(/^Mozilla\\//, '');
        Object.defineProperty(navigator, 'appVersion', {{
            get: () => appVersion,
            configurable: true
        }});
    }} catch (e) {{}}

}})();
""".strip()


# Auto-register on import
SpooferRegistry().register(NavigatorSpoofer())
