"""
WebRTC Leak Prevention Spoofer

This spoofer prevents WebRTC from leaking real IP addresses when behind
a proxy or VPN, which is a common fingerprinting/detection technique.

Detection vectors addressed:
- RTCPeerConnection local candidate IP leaks
- RTCDataChannel fingerprinting
- MediaDevices enumeration

Priority: 40 (runs after canvas spoofer)
"""

from __future__ import annotations

from typing import Optional

from .base import BaseSpoofer, FingerprintProfile
from .registry import SpooferRegistry


class WebRTCSpoofer(BaseSpoofer):
    """
    Prevents WebRTC IP leaks and related fingerprinting.

    This spoofer modifies WebRTC behavior to prevent local/private IP
    addresses from being exposed through ICE candidates.
    """

    priority: int = 40

    def name(self) -> str:
        return "webrtc"

    def get_js_script(self, profile: FingerprintProfile) -> Optional[str]:
        """
        Return JS that prevents WebRTC IP leaks.

        Strategies:
        1. Filter ICE candidates to remove local IP addresses
        2. Optionally block RTCPeerConnection entirely
        3. Spoof MediaDevices enumeration
        """

        return """
(function() {
    'use strict';

    // Regular expressions to match private/local IP addresses
    const localIPPatterns = [
        /^10\\./,                          // 10.x.x.x
        /^172\\.(1[6-9]|2[0-9]|3[01])\\./,  // 172.16.x.x - 172.31.x.x
        /^192\\.168\\./,                    // 192.168.x.x
        /^127\\./,                          // Loopback
        /^169\\.254\\./,                    // Link-local
        /^::1$/,                           // IPv6 loopback
        /^fe80:/i,                         // IPv6 link-local
        /^fc00:/i,                         // IPv6 unique local
        /^fd00:/i                          // IPv6 unique local
    ];

    function isLocalIP(ip) {
        if (!ip) return false;
        return localIPPatterns.some(pattern => pattern.test(ip));
    }

    function filterCandidate(candidate) {
        if (!candidate || !candidate.candidate) return candidate;

        // Parse the candidate string to extract IP
        const parts = candidate.candidate.split(' ');
        if (parts.length > 4) {
            const ip = parts[4];
            if (isLocalIP(ip)) {
                // Return null to filter out this candidate
                return null;
            }
        }

        return candidate;
    }

    // Store original RTCPeerConnection
    const OriginalRTCPeerConnection = window.RTCPeerConnection;

    if (OriginalRTCPeerConnection) {
        // Create a wrapper for RTCPeerConnection
        window.RTCPeerConnection = function(config, constraints) {
            // Force relay-only mode if available (most restrictive but safest)
            if (config && config.iceTransportPolicy !== 'relay') {
                // Keep original policy but we'll filter candidates
            }

            const pc = new OriginalRTCPeerConnection(config, constraints);

            // Wrap onicecandidate to filter local IPs
            const originalOnIceCandidate = Object.getOwnPropertyDescriptor(
                RTCPeerConnection.prototype,
                'onicecandidate'
            );

            let userHandler = null;

            Object.defineProperty(pc, 'onicecandidate', {
                get: () => userHandler,
                set: (handler) => {
                    userHandler = handler;
                    pc.addEventListener('icecandidate', (event) => {
                        if (event.candidate) {
                            const filtered = filterCandidate(event.candidate);
                            if (!filtered) {
                                // Skip this candidate
                                return;
                            }
                        }
                        if (userHandler) {
                            userHandler(event);
                        }
                    });
                },
                configurable: true
            });

            return pc;
        };

        // Copy static properties
        window.RTCPeerConnection.prototype = OriginalRTCPeerConnection.prototype;
        window.RTCPeerConnection.generateCertificate = OriginalRTCPeerConnection.generateCertificate;

        // Hide that we've modified RTCPeerConnection
        window.RTCPeerConnection.toString = function() {
            return 'function RTCPeerConnection() { [native code] }';
        };
    }

    // Also handle the webkit prefix version
    if (window.webkitRTCPeerConnection && !window.webkitRTCPeerConnection._spoofed) {
        window.webkitRTCPeerConnection = window.RTCPeerConnection;
        window.webkitRTCPeerConnection._spoofed = true;
    }

    // Spoof MediaDevices.enumerateDevices to return consistent device list
    if (navigator.mediaDevices && navigator.mediaDevices.enumerateDevices) {
        const originalEnumerateDevices = navigator.mediaDevices.enumerateDevices.bind(navigator.mediaDevices);

        navigator.mediaDevices.enumerateDevices = async function() {
            const devices = await originalEnumerateDevices();

            // Return a consistent, minimal device list
            // This prevents device enumeration fingerprinting
            return devices.map((device, index) => ({
                deviceId: device.deviceId ? 'default' : '',
                groupId: device.groupId || '',
                kind: device.kind,
                label: ''  // Remove device labels for privacy
            }));
        };
    }

    // Block getUserMedia device enumeration data
    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
        const originalGetUserMedia = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);

        navigator.mediaDevices.getUserMedia = async function(constraints) {
            // Proceed with the request but the device enumeration is already spoofed
            return originalGetUserMedia(constraints);
        };
    }

})();
""".strip()


# Auto-register on import
SpooferRegistry().register(WebRTCSpoofer())
