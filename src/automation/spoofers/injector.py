"""
CDP Injector (Unified Injection Entrypoint)

This module defines the Phase 1 "CDPInjector", responsible for injecting
JavaScript-based spoofers via Chrome DevTools Protocol (CDP).

Why a dedicated injector:
- Keeps all CDP calling conventions and compatibility workarounds in one place.
- Provides a single entrypoint to inject *all enabled* spoofers, ordered by
  priority, matching the project's "module-level control" decision.

DrissionPage integration notes (Phase 1):
- DrissionPage's CDP execution API surface may differ by version/configuration.
  This injector therefore uses a best-effort adapter approach:
  - Prefer page.run_cdp(method, **params)
  - Fallback to page.cdp.run(method, **params)
  - Fallback to page.driver.run_cdp(method, **params)
  If none are available, a BrowserError is raised.

Injection strategy:
- Default: Page.addScriptToEvaluateOnNewDocument so the script runs before any
  site JavaScript executes, which is required for most fingerprint overrides.
"""

from __future__ import annotations

from typing import Any, List, Mapping, Optional

from .base import BaseSpoofer, FingerprintProfile
from .registry import SpooferRegistry
from ...utils.config import SpooferConfig
from ...utils.errors import BrowserError
from ...utils.logger import get_logger

logger = get_logger(__name__)


class CDPInjector:
    """
    Unified CDP injection entrypoint for all registered spoofers.

    Args:
        registry: Optional SpooferRegistry instance. Defaults to the singleton.
        config: Optional default SpooferConfig. If not provided, inject_all_spoofers()
            attempts to read Config.get_instance().spoofers, falling back to defaults.
    """

    def __init__(
        self,
        registry: Optional[SpooferRegistry] = None,
        config: Optional[SpooferConfig] = None,
    ) -> None:
        self._registry = registry or SpooferRegistry()
        self._config = config

    def _resolve_config(self, config: Optional[SpooferConfig]) -> SpooferConfig:
        if config is not None:
            return config
        if self._config is not None:
            return self._config

        # Lazy import to avoid coupling at import time and allow usage in tests.
        try:
            from ...utils.config import Config  # pylint: disable=import-outside-toplevel

            return Config.get_instance().spoofers
        except Exception:
            return SpooferConfig()

    def _call_cdp(self, page: Any, method: str, params: Optional[Mapping[str, Any]] = None) -> Any:
        """
        Execute a CDP command using a best-effort adapter.

        Args:
            page: DrissionPage ChromiumPage-like object.
            method: CDP method name (e.g., "Page.addScriptToEvaluateOnNewDocument").
            params: Command parameters.

        Returns:
            CDP command result from the underlying implementation.

        Raises:
            BrowserError: If no compatible CDP executor is found.
        """

        payload = dict(params or {})

        # 1) DrissionPage commonly exposes run_cdp on the page object.
        run_cdp = getattr(page, "run_cdp", None)
        if callable(run_cdp):
            try:
                return run_cdp(method, **payload)
            except TypeError:
                return run_cdp(method, payload)

        # 2) Some variants expose a cdp runner object.
        cdp = getattr(page, "cdp", None)
        if cdp is not None:
            cdp_run = getattr(cdp, "run", None)
            if callable(cdp_run):
                try:
                    return cdp_run(method, **payload)
                except TypeError:
                    return cdp_run(method, payload)

        # 3) Driver-style fallback.
        driver = getattr(page, "driver", None)
        if driver is not None:
            driver_run = getattr(driver, "run_cdp", None)
            if callable(driver_run):
                try:
                    return driver_run(method, **payload)
                except TypeError:
                    return driver_run(method, payload)

        raise BrowserError(
            "Page does not expose a compatible CDP execution API",
            details={"method": method, "page_type": type(page).__name__},
        )

    def inject_script(self, page: Any, script: str, *, run_on_new_document: bool = True) -> Any:
        """
        Inject a JS program via CDP.

        Args:
            page: DrissionPage ChromiumPage-like object.
            script: JS program source code.
            run_on_new_document: If True, inject via Page.addScriptToEvaluateOnNewDocument.
                If False, evaluate immediately via Runtime.evaluate.

        Returns:
            Underlying CDP command result (implementation-dependent).
        """

        if not script or not script.strip():
            return None

        if run_on_new_document:
            # Ensure domain is enabled; harmless if already enabled.
            self._call_cdp(page, "Page.enable", {})
            return self._call_cdp(
                page,
                "Page.addScriptToEvaluateOnNewDocument",
                {"source": script},
            )

        self._call_cdp(page, "Runtime.enable", {})
        return self._call_cdp(
            page,
            "Runtime.evaluate",
            {
                "expression": script,
                "includeCommandLineAPI": True,
                "returnByValue": False,
            },
        )

    def _is_spoofer_enabled(self, spoofer: BaseSpoofer, config: SpooferConfig) -> bool:
        name = spoofer.name()
        if name in config.modules:
            return bool(config.modules[name])
        return True

    def inject_all_spoofers(
        self,
        page: Any,
        profile: FingerprintProfile,
        *,
        config: Optional[SpooferConfig] = None,
    ) -> List[str]:
        """
        Inject all enabled spoofers in priority order.

        Flow:
        1) Resolve SpooferConfig (global enabled + per-module toggles).
        2) Iterate all registered spoofers (sorted).
        3) For each enabled spoofer:
           - call pre_navigation(...)
           - inject JS script if provided

        Args:
            page: DrissionPage ChromiumPage-like object.
            profile: Fingerprint profile used to generate deterministic scripts.
            config: Optional SpooferConfig override.

        Returns:
            List of spoofer names successfully injected (JS-based spoofers only).
        """

        spoofer_config = self._resolve_config(config)
        if not spoofer_config.enabled:
            return []

        injected: List[str] = []

        for spoofer in self._registry.get_all():
            if not self._is_spoofer_enabled(spoofer, spoofer_config):
                continue

            try:
                spoofer.pre_navigation(page=page, profile=profile, config=spoofer_config)
            except TypeError:
                # Backward-compatible call style if a spoofer uses positional args.
                spoofer.pre_navigation(page, profile, spoofer_config)

            script = spoofer.get_js_script(profile)
            if not script:
                continue

            try:
                self.inject_script(page, script, run_on_new_document=True)
                injected.append(spoofer.name())
            except Exception as e:
                logger.error(f"Failed to inject spoofer {spoofer.name()}: {type(e).__name__}: {e}")
                raise

        return injected
