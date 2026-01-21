"""
User-Agent Client Hints (UACH) Spoofer

This spoofer handles the new User-Agent Client Hints API that modern browsers
use to provide detailed browser/device information. Google heavily uses UACH
for bot detection.

Detection vectors addressed:
- navigator.userAgentData property
- navigator.userAgentData.getHighEntropyValues() method
- navigator.userAgentData.brands array
- navigator.userAgentData.mobile property
- navigator.userAgentData.platform property

Priority: 15 (runs early, after automation spoofer)
"""

from __future__ import annotations

import json
from typing import Optional

from .base import BaseSpoofer, FingerprintProfile
from .registry import SpooferRegistry


class ClientHintsSpoofer(BaseSpoofer):
    """
    Spoofs User-Agent Client Hints (UACH) API.

    Google and other sites use UACH to get detailed browser information.
    Automation tools often have missing or inconsistent UACH data, which
    triggers bot detection.
    """

    priority: int = 15

    def name(self) -> str:
        return "client_hints"

    def _get_brands(self, profile: FingerprintProfile) -> list:
        """
        Generate brand list based on profile.

        Returns a realistic brand array for Chromium-based browsers.
        IMPORTANT: Version must match User-Agent to avoid detection!
        """
        # Fixed major version - MUST match User-Agent string in browser.py
        major_version = 131

        return [
            {"brand": "Google Chrome", "version": str(major_version)},
            {"brand": "Chromium", "version": str(major_version)},
            {"brand": "Not_A Brand", "version": "24"},
        ]

    def _get_full_version(self, profile: FingerprintProfile) -> str:
        """
        Generate a realistic full version string.
        IMPORTANT: Major version must match User-Agent!
        """
        seed_int = int(profile.seed[:8], 16)
        major = 131  # Must match User-Agent
        minor = 0
        build = 6778 + (seed_int % 100)
        patch = seed_int % 200
        return f"{major}.{minor}.{build}.{patch}"

    def get_js_script(self, profile: FingerprintProfile) -> Optional[str]:
        """
        Return JS that spoofs User-Agent Client Hints.
        """
        brands = self._get_brands(profile)
        full_version = self._get_full_version(profile)

        # Normalize platform name for UACH
        raw_platform = profile.platform or "Win32"
        if "win" in raw_platform.lower():
            platform = "Windows"
            platform_version = "15.0.0"  # Windows 11
        elif "mac" in raw_platform.lower():
            platform = "macOS"
            platform_version = "14.0.0"
        elif "linux" in raw_platform.lower():
            platform = "Linux"
            platform_version = "6.0.0"
        else:
            platform = "Windows"
            platform_version = "15.0.0"

        brands_json = json.dumps(brands)

        return f"""
(function() {{
    'use strict';

    const brands = {brands_json};
    const fullVersion = "{full_version}";
    const platform = "{platform}";
    const platformVersion = "{platform_version}";
    const mobile = false;
    const model = "";
    const architecture = "x86";
    const bitness = "64";
    const wow64 = false;

    // Create a proper NavigatorUAData-like object
    const userAgentData = {{
        brands: brands,
        mobile: mobile,
        platform: platform,

        getHighEntropyValues: function(hints) {{
            return Promise.resolve({{
                brands: brands,
                mobile: mobile,
                platform: platform,
                platformVersion: platformVersion,
                architecture: architecture,
                bitness: bitness,
                model: model,
                uaFullVersion: fullVersion,
                fullVersionList: brands.map(b => ({{
                    brand: b.brand,
                    version: fullVersion
                }})),
                wow64: wow64
            }});
        }},

        toJSON: function() {{
            return {{
                brands: this.brands,
                mobile: this.mobile,
                platform: this.platform
            }};
        }}
    }};

    // Make it look like a native object
    Object.setPrototypeOf(userAgentData, Object.create(null));

    // Define on navigator
    try {{
        Object.defineProperty(navigator, 'userAgentData', {{
            get: function() {{ return userAgentData; }},
            configurable: true,
            enumerable: true
        }});
    }} catch (e) {{}}

    // Ensure the getHighEntropyValues function looks native
    try {{
        const originalToString = Function.prototype.toString;
        const nativeCode = 'function getHighEntropyValues() {{ [native code] }}';

        Object.defineProperty(userAgentData.getHighEntropyValues, 'toString', {{
            value: function() {{ return nativeCode; }},
            configurable: true
        }});
    }} catch (e) {{}}

}})();
""".strip()


# Auto-register on import
SpooferRegistry().register(ClientHintsSpoofer())
