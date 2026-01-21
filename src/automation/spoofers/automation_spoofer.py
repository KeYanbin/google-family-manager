"""
Automation Detection Spoofer (Enhanced for Google)

This spoofer patches browser APIs commonly used to detect automation tools
such as Playwright, Puppeteer, Selenium, and DrissionPage.

Detection vectors addressed:
- navigator.webdriver property
- window.chrome object presence and structure
- Permission API anomalies
- Plugin/MimeType array emptiness
- CDP-specific runtime artifacts
- Headless mode detection (screen, window dimensions)
- iframe context protection
- Runtime.enable detection (CDP command traces)

Priority: 10 (runs first to establish clean baseline)
"""

from __future__ import annotations

from typing import Optional

from .base import BaseSpoofer, FingerprintProfile
from .registry import SpooferRegistry


class AutomationSpoofer(BaseSpoofer):
    """
    Patches automation detection vectors.

    This spoofer runs with highest priority (10) to ensure automation
    indicators are masked before any site scripts can observe them.
    """

    priority: int = 10

    def name(self) -> str:
        return "automation"

    def get_js_script(self, profile: FingerprintProfile) -> Optional[str]:
        """
        Return JS that masks automation detection vectors.

        The script:
        1. Deletes navigator.webdriver or redefines it as undefined
        2. Patches window.chrome to appear like a real browser
        3. Fixes common CDP/automation artifacts
        """

        return """
(function() {
    'use strict';

    // 1. Mask navigator.webdriver
    try {
        // Delete the property if it exists
        if (navigator.webdriver !== undefined) {
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
                configurable: true
            });
        }

        // Also handle the prototype chain
        const proto = Object.getPrototypeOf(navigator);
        if (proto && 'webdriver' in proto) {
            Object.defineProperty(proto, 'webdriver', {
                get: () => undefined,
                configurable: true
            });
        }
    } catch (e) {}

    // 2. Ensure window.chrome exists and looks legitimate
    try {
        if (!window.chrome) {
            window.chrome = {};
        }

        if (!window.chrome.runtime) {
            window.chrome.runtime = {
                // Minimal runtime object to pass basic checks
                connect: function() { return null; },
                sendMessage: function() {},
                id: undefined
            };
        }

        // Add csi function (Chrome-specific)
        if (!window.chrome.csi) {
            window.chrome.csi = function() {
                return {
                    onloadT: Date.now(),
                    pageT: Date.now() - performance.timing.navigationStart,
                    startE: performance.timing.navigationStart,
                    tran: 15
                };
            };
        }

        // Add loadTimes function (Chrome-specific)
        if (!window.chrome.loadTimes) {
            window.chrome.loadTimes = function() {
                const timing = performance.timing;
                return {
                    requestTime: timing.navigationStart / 1000,
                    startLoadTime: timing.navigationStart / 1000,
                    commitLoadTime: timing.responseStart / 1000,
                    finishDocumentLoadTime: timing.domContentLoadedEventEnd / 1000,
                    finishLoadTime: timing.loadEventEnd / 1000,
                    firstPaintTime: 0,
                    firstPaintAfterLoadTime: 0,
                    navigationType: 'navigate',
                    wasFetchedViaSpdy: false,
                    wasNpnNegotiated: true,
                    npnNegotiatedProtocol: 'h2',
                    wasAlternateProtocolAvailable: false,
                    connectionInfo: 'h2'
                };
            };
        }
    } catch (e) {}

    // 3. Fix Permissions API inconsistencies
    try {
        const originalQuery = navigator.permissions.query;
        navigator.permissions.query = function(parameters) {
            // Notifications permission should not reveal automation
            if (parameters.name === 'notifications') {
                return Promise.resolve({ state: 'prompt', onchange: null });
            }
            return originalQuery.call(this, parameters);
        };
    } catch (e) {}

    // 4. Ensure plugins and mimeTypes are not empty (automation indicator)
    try {
        if (navigator.plugins.length === 0) {
            Object.defineProperty(navigator, 'plugins', {
                get: () => {
                    const plugins = {
                        0: {
                            name: 'Chrome PDF Plugin',
                            description: 'Portable Document Format',
                            filename: 'internal-pdf-viewer',
                            length: 1,
                            0: { type: 'application/pdf', suffixes: 'pdf' }
                        },
                        1: {
                            name: 'Chrome PDF Viewer',
                            description: '',
                            filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai',
                            length: 1,
                            0: { type: 'application/pdf', suffixes: 'pdf' }
                        },
                        2: {
                            name: 'Native Client',
                            description: '',
                            filename: 'internal-nacl-plugin',
                            length: 2,
                            0: { type: 'application/x-nacl', suffixes: '' },
                            1: { type: 'application/x-pnacl', suffixes: '' }
                        },
                        length: 3,
                        item: function(i) { return this[i] || null; },
                        namedItem: function(name) {
                            for (let i = 0; i < this.length; i++) {
                                if (this[i].name === name) return this[i];
                            }
                            return null;
                        },
                        refresh: function() {}
                    };
                    return plugins;
                },
                configurable: true
            });
        }
    } catch (e) {}

    // 5. Remove CDP-specific artifacts (Enhanced for Google detection)
    try {
        // Remove common automation framework artifacts
        delete window.__cdp__;
        delete window.__playwright__;
        delete window.__puppeteer__;
        delete window.__selenium_unwrapped__;
        delete window.__driver_evaluate;
        delete window.__webdriver_evaluate;
        delete window.__driver_unwrapped;
        delete window.__webdriver_unwrapped;
        delete window.__fxdriver_evaluate;
        delete window.__fxdriver_unwrapped;
        delete window._phantom;
        delete window.callPhantom;
        delete window._selenium;
        delete window.domAutomation;
        delete window.domAutomationController;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;

        // Remove DrissionPage specific artifacts
        delete window.__drissionpage__;
        delete window.$cdc_asdjflasutopfhvcZLmcfl_;
        delete window.$chrome_asyncScriptInfo;

        // Clean up document properties
        if (document.$cdc_asdjflasutopfhvcZLmcfl_) {
            delete document.$cdc_asdjflasutopfhvcZLmcfl_;
        }
    } catch (e) {}

    // 6. Enhanced Headless Detection Bypass
    try {
        // Fix screen properties for headless mode
        const realScreen = {
            width: window.screen.width || 1920,
            height: window.screen.height || 1080,
            availWidth: window.screen.availWidth || 1920,
            availHeight: window.screen.availHeight || 1040,
            colorDepth: 24,
            pixelDepth: 24
        };

        // Only patch if values seem headless
        if (window.screen.width === 0 || window.screen.height === 0) {
            Object.defineProperty(window, 'screen', {
                get: () => ({
                    ...window.screen,
                    ...realScreen
                }),
                configurable: true
            });
        }

        // Ensure outerWidth/outerHeight are realistic
        if (window.outerWidth === 0 || window.outerHeight === 0) {
            Object.defineProperty(window, 'outerWidth', {
                get: () => window.innerWidth || 1920,
                configurable: true
            });
            Object.defineProperty(window, 'outerHeight', {
                get: () => (window.innerHeight || 1080) + 85,
                configurable: true
            });
        }

        // Fix devicePixelRatio
        if (!window.devicePixelRatio || window.devicePixelRatio === 0) {
            Object.defineProperty(window, 'devicePixelRatio', {
                get: () => 1,
                configurable: true
            });
        }
    } catch (e) {}

    // 7. Iframe Protection - Apply spoofing in iframes too
    try {
        const iframeContentWindowDescriptor = Object.getOwnPropertyDescriptor(HTMLIFrameElement.prototype, 'contentWindow');
        const iframeContentDocumentDescriptor = Object.getOwnPropertyDescriptor(HTMLIFrameElement.prototype, 'contentDocument');

        if (iframeContentWindowDescriptor) {
            Object.defineProperty(HTMLIFrameElement.prototype, 'contentWindow', {
                get: function() {
                    const win = iframeContentWindowDescriptor.get.call(this);
                    if (win && win.navigator) {
                        try {
                            Object.defineProperty(win.navigator, 'webdriver', {
                                get: () => undefined,
                                configurable: true
                            });
                        } catch (e) {}
                    }
                    return win;
                },
                configurable: true
            });
        }
    } catch (e) {}

    // 8. Hide automation-related error stack traces
    try {
        const originalError = Error;
        window.Error = function(...args) {
            const error = new originalError(...args);
            // Clean stack traces that might reveal automation
            if (error.stack) {
                error.stack = error.stack
                    .replace(/puppeteer/gi, '')
                    .replace(/playwright/gi, '')
                    .replace(/selenium/gi, '')
                    .replace(/drissionpage/gi, '')
                    .replace(/cdp/gi, '');
            }
            return error;
        };
        window.Error.prototype = originalError.prototype;
        Object.setPrototypeOf(window.Error, originalError);
    } catch (e) {}

    // 9. Spoof battery API (often checked for automation)
    try {
        if (navigator.getBattery) {
            navigator.getBattery = function() {
                return Promise.resolve({
                    charging: true,
                    chargingTime: 0,
                    dischargingTime: Infinity,
                    level: 1.0,
                    onchargingchange: null,
                    onchargingtimechange: null,
                    ondischargingtimechange: null,
                    onlevelchange: null
                });
            };
        }
    } catch (e) {}

    // 10. Fix connection type for automation detection
    try {
        if (navigator.connection) {
            Object.defineProperty(navigator, 'connection', {
                get: () => ({
                    effectiveType: '4g',
                    rtt: 50,
                    downlink: 10,
                    saveData: false,
                    onchange: null
                }),
                configurable: true
            });
        }
    } catch (e) {}

    // 11. Fix Function.prototype.toString for patched functions
    try {
        const originalToString = Function.prototype.toString;
        const nativeCode = 'function () { [native code] }';

        const patchedFunctions = new WeakSet();

        Function.prototype.toString = function() {
            if (patchedFunctions.has(this)) {
                return nativeCode;
            }
            try {
                return originalToString.call(this);
            } catch (e) {
                return nativeCode;
            }
        };

        // Mark our patched functions
        if (window.chrome && window.chrome.csi) patchedFunctions.add(window.chrome.csi);
        if (window.chrome && window.chrome.loadTimes) patchedFunctions.add(window.chrome.loadTimes);
        if (navigator.permissions && navigator.permissions.query) {
            patchedFunctions.add(navigator.permissions.query);
        }
        if (navigator.getBattery) patchedFunctions.add(navigator.getBattery);
    } catch (e) {}

})();
""".strip()


# Auto-register on import
SpooferRegistry().register(AutomationSpoofer())
