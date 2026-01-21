"""
Canvas Fingerprint Spoofer

This spoofer adds subtle noise to canvas operations to prevent canvas
fingerprinting while maintaining visual consistency.

Detection vectors addressed:
- CanvasRenderingContext2D.getImageData() fingerprinting
- HTMLCanvasElement.toDataURL() fingerprinting
- HTMLCanvasElement.toBlob() fingerprinting

Priority: 30 (runs after navigator spoofer)
"""

from __future__ import annotations

from typing import Optional

from .base import BaseSpoofer, FingerprintProfile
from .registry import SpooferRegistry


class CanvasSpoofer(BaseSpoofer):
    """
    Adds deterministic noise to canvas operations.

    Uses the FingerprintProfile seed to generate consistent noise that
    remains stable across sessions while preventing fingerprint matching.
    """

    priority: int = 30

    def name(self) -> str:
        return "canvas"

    def get_js_script(self, profile: FingerprintProfile) -> Optional[str]:
        """
        Return JS that adds noise to canvas fingerprinting methods.

        The noise is seeded from FingerprintProfile.seed for consistency.
        """

        # Use first 16 chars of seed as noise seed
        noise_seed = profile.seed[:16]

        return f"""
(function() {{
    'use strict';

    // Seeded random number generator (Mulberry32)
    function createSeededRandom(seed) {{
        let h = 0;
        for (let i = 0; i < seed.length; i++) {{
            h = Math.imul(31, h) + seed.charCodeAt(i) | 0;
        }}
        return function() {{
            h |= 0;
            h = h + 0x6D2B79F5 | 0;
            let t = Math.imul(h ^ h >>> 15, 1 | h);
            t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
            return ((t ^ t >>> 14) >>> 0) / 4294967296;
        }};
    }}

    const seededRandom = createSeededRandom("{noise_seed}");

    // Generate a small noise value (-0.1 to 0.1 range per channel)
    function getNoiseValue() {{
        return (seededRandom() - 0.5) * 0.2;
    }}

    // Patch getImageData to add subtle noise
    const originalGetImageData = CanvasRenderingContext2D.prototype.getImageData;
    CanvasRenderingContext2D.prototype.getImageData = function() {{
        const imageData = originalGetImageData.apply(this, arguments);

        // Add noise to a subset of pixels (every 10th pixel to avoid heavy performance impact)
        const data = imageData.data;
        for (let i = 0; i < data.length; i += 40) {{  // Every 10th pixel (RGBA = 4 bytes)
            // Add small noise to RGB channels only, not alpha
            for (let j = 0; j < 3; j++) {{
                const noise = Math.floor(getNoiseValue() * 2);
                data[i + j] = Math.max(0, Math.min(255, data[i + j] + noise));
            }}
        }}

        return imageData;
    }};

    // Patch toDataURL
    const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
    HTMLCanvasElement.prototype.toDataURL = function() {{
        // For small canvases used for fingerprinting, add noise
        if (this.width <= 500 && this.height <= 200) {{
            try {{
                const ctx = this.getContext('2d');
                if (ctx) {{
                    // Add a nearly invisible pixel modification
                    const imageData = ctx.getImageData(0, 0, this.width, this.height);
                    const data = imageData.data;

                    // Modify a few random pixels based on seed
                    for (let i = 0; i < 10; i++) {{
                        const pixelIndex = Math.floor(seededRandom() * (data.length / 4)) * 4;
                        for (let j = 0; j < 3; j++) {{
                            const noise = Math.floor(seededRandom() * 3) - 1;
                            data[pixelIndex + j] = Math.max(0, Math.min(255, data[pixelIndex + j] + noise));
                        }}
                    }}

                    ctx.putImageData(imageData, 0, 0);
                }}
            }} catch (e) {{
                // Ignore errors (cross-origin, etc.)
            }}
        }}

        return originalToDataURL.apply(this, arguments);
    }};

    // Patch toBlob
    const originalToBlob = HTMLCanvasElement.prototype.toBlob;
    HTMLCanvasElement.prototype.toBlob = function(callback, type, quality) {{
        // For small canvases, add noise similar to toDataURL
        if (this.width <= 500 && this.height <= 200) {{
            try {{
                const ctx = this.getContext('2d');
                if (ctx) {{
                    const imageData = ctx.getImageData(0, 0, this.width, this.height);
                    const data = imageData.data;

                    for (let i = 0; i < 10; i++) {{
                        const pixelIndex = Math.floor(seededRandom() * (data.length / 4)) * 4;
                        for (let j = 0; j < 3; j++) {{
                            const noise = Math.floor(seededRandom() * 3) - 1;
                            data[pixelIndex + j] = Math.max(0, Math.min(255, data[pixelIndex + j] + noise));
                        }}
                    }}

                    ctx.putImageData(imageData, 0, 0);
                }}
            }} catch (e) {{}}
        }}

        return originalToBlob.call(this, callback, type, quality);
    }};

    // Protect toString to hide patches
    const nativeCode = 'function getImageData() {{ [native code] }}';
    const patchedFunctions = [
        CanvasRenderingContext2D.prototype.getImageData,
        HTMLCanvasElement.prototype.toDataURL,
        HTMLCanvasElement.prototype.toBlob
    ];

    const originalToString = Function.prototype.toString;
    Function.prototype.toString = function() {{
        if (patchedFunctions.includes(this)) {{
            return nativeCode.replace('getImageData', this.name || 'anonymous');
        }}
        return originalToString.call(this);
    }};

}})();
""".strip()


# Auto-register on import
SpooferRegistry().register(CanvasSpoofer())
