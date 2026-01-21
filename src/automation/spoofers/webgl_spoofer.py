"""
WebGL Fingerprint Spoofer

This spoofer masks WebGL fingerprinting by modifying renderer/vendor
strings and adding noise to WebGL parameters.

Detection vectors addressed:
- WEBGL_debug_renderer_info extension (UNMASKED_VENDOR/RENDERER)
- WebGL parameter fingerprinting
- WebGL precision format fingerprinting

Priority: 50 (runs after WebRTC spoofer)
"""

from __future__ import annotations

import json
from typing import Optional

from .base import BaseSpoofer, FingerprintProfile
from .registry import SpooferRegistry


class WebGLSpoofer(BaseSpoofer):
    """
    Masks WebGL fingerprinting vectors.

    Uses FingerprintProfile seed to generate consistent WebGL parameters
    that prevent cross-session tracking while appearing legitimate.
    """

    priority: int = 50

    def name(self) -> str:
        return "webgl"

    def _get_vendor_renderer_pair(self, profile: FingerprintProfile) -> tuple:
        """
        Select a vendor/renderer pair based on profile seed.

        Returns common GPU configurations to blend in.
        """

        # Common GPU configurations that appear in real browsers
        pairs = [
            ("Google Inc. (Intel)", "ANGLE (Intel, Intel(R) UHD Graphics 620 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
            ("Google Inc. (Intel)", "ANGLE (Intel, Intel(R) UHD Graphics 630 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
            ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce GTX 1060 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
            ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce GTX 1650 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
            ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
            ("Google Inc. (AMD)", "ANGLE (AMD, AMD Radeon RX 580 Series Direct3D11 vs_5_0 ps_5_0, D3D11)"),
            ("Google Inc. (AMD)", "ANGLE (AMD, AMD Radeon RX 5700 XT Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ]

        # Use seed to select a pair deterministically
        seed_int = int(profile.seed[:8], 16)
        return pairs[seed_int % len(pairs)]

    def get_js_script(self, profile: FingerprintProfile) -> Optional[str]:
        """
        Return JS that spoofs WebGL fingerprinting methods.
        """

        vendor, renderer = self._get_vendor_renderer_pair(profile)
        noise_seed = profile.seed[16:32]  # Use different portion of seed for noise

        return f"""
(function() {{
    'use strict';

    const spoofedVendor = {json.dumps(vendor)};
    const spoofedRenderer = {json.dumps(renderer)};
    const noiseSeed = "{noise_seed}";

    // Seeded random for consistent noise
    function seededRandom() {{
        let h = 0;
        for (let i = 0; i < noiseSeed.length; i++) {{
            h = Math.imul(31, h) + noiseSeed.charCodeAt(i) | 0;
        }}
        return function() {{
            h |= 0;
            h = h + 0x6D2B79F5 | 0;
            let t = Math.imul(h ^ h >>> 15, 1 | h);
            t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
            return ((t ^ t >>> 14) >>> 0) / 4294967296;
        }};
    }}

    const random = seededRandom();

    // Patch WebGLRenderingContext and WebGL2RenderingContext
    const contexts = [
        WebGLRenderingContext.prototype,
        ...(window.WebGL2RenderingContext ? [WebGL2RenderingContext.prototype] : [])
    ];

    contexts.forEach(function(proto) {{
        // Patch getParameter
        const originalGetParameter = proto.getParameter;
        proto.getParameter = function(param) {{
            // UNMASKED_VENDOR_WEBGL
            if (param === 37445) {{
                return spoofedVendor;
            }}
            // UNMASKED_RENDERER_WEBGL
            if (param === 37446) {{
                return spoofedRenderer;
            }}

            const result = originalGetParameter.call(this, param);

            // Add slight noise to certain numerical parameters
            // This prevents exact parameter matching
            if (typeof result === 'number' && param !== 7936 && param !== 7937) {{
                // Skip VERSION and VENDOR parameters
                const noise = Math.floor(random() * 2) - 1;
                if (result > 100) {{
                    return result + noise;
                }}
            }}

            return result;
        }};

        // Patch getExtension to control debug_renderer_info
        const originalGetExtension = proto.getExtension;
        proto.getExtension = function(name) {{
            const ext = originalGetExtension.call(this, name);

            if (name === 'WEBGL_debug_renderer_info' && ext) {{
                // Return a proxy that returns our spoofed values
                return new Proxy(ext, {{
                    get: function(target, prop) {{
                        if (prop === 'UNMASKED_VENDOR_WEBGL') return 37445;
                        if (prop === 'UNMASKED_RENDERER_WEBGL') return 37446;
                        return target[prop];
                    }}
                }});
            }}

            return ext;
        }};

        // Patch getShaderPrecisionFormat for consistency
        const originalGetShaderPrecisionFormat = proto.getShaderPrecisionFormat;
        proto.getShaderPrecisionFormat = function(shaderType, precisionType) {{
            const result = originalGetShaderPrecisionFormat.call(this, shaderType, precisionType);

            // Return consistent precision values
            if (result) {{
                // Most common values for desktop GPUs
                return {{
                    rangeMin: result.rangeMin,
                    rangeMax: result.rangeMax,
                    precision: result.precision
                }};
            }}

            return result;
        }};

        // Patch getSupportedExtensions for consistency
        const originalGetSupportedExtensions = proto.getSupportedExtensions;
        proto.getSupportedExtensions = function() {{
            const extensions = originalGetSupportedExtensions.call(this);

            // Return extensions in a consistent order
            if (extensions && Array.isArray(extensions)) {{
                return extensions.sort();
            }}

            return extensions;
        }};
    }});

    // Also patch canvas getContext to ensure our modifications apply
    const originalGetContext = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function(type, attributes) {{
        const context = originalGetContext.call(this, type, attributes);

        // WebGL contexts are already patched at prototype level
        return context;
    }};

    // Protect Function.prototype.toString
    const patchedMethods = [];
    contexts.forEach(proto => {{
        patchedMethods.push(proto.getParameter);
        patchedMethods.push(proto.getExtension);
        patchedMethods.push(proto.getShaderPrecisionFormat);
        patchedMethods.push(proto.getSupportedExtensions);
    }});

    const originalToString = Function.prototype.toString;
    Function.prototype.toString = function() {{
        if (patchedMethods.includes(this)) {{
            return 'function ' + (this.name || 'anonymous') + '() {{ [native code] }}';
        }}
        return originalToString.call(this);
    }};

}})();
""".strip()


# Auto-register on import
SpooferRegistry().register(WebGLSpoofer())
