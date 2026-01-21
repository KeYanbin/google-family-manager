"""
Browser Manager Module
DrissionPage browser lifecycle and context management

使用 DrissionPage 替代 Playwright，提供更好的反检测能力
"""

import time
from pathlib import Path
from typing import Optional, Callable, Union, List
from contextlib import contextmanager
from datetime import datetime

from DrissionPage import Chromium, ChromiumOptions, ChromiumPage
from DrissionPage.errors import ElementNotFoundError, PageDisconnectedError

from ..utils.config import Config
from ..utils.logger import get_logger, log_operation_start, log_operation_success, log_operation_error
from ..utils.errors import BrowserError, AppError

logger = get_logger(__name__)


class BrowserManager:
    """
    Manages DrissionPage browser lifecycle

    Features:
    - Uses real Chrome/Edge browser (anti-detection)
    - Persistent user data for session storage
    - Automatic screenshot capture on errors
    - Support for system Edge browser
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize browser manager

        Args:
            config: Application configuration (uses default if not provided)
        """
        self.config = config or Config.get_instance()
        self._browser: Optional[Chromium] = None
        self._page: Optional[ChromiumPage] = None
        self._is_running = False
        self._user_data_path: Optional[Path] = None

        # Callbacks for state changes
        self._on_page_load: Optional[Callable[[str], None]] = None
        self._on_error: Optional[Callable[[Exception], None]] = None

    @property
    def is_running(self) -> bool:
        """Check if browser is currently running and connected"""
        if not self._is_running or self._page is None:
            return False

        # Verify the browser connection is still alive
        try:
            # Try to access a simple property - if browser disconnected, this will fail
            _ = self._page.url
            return True
        except PageDisconnectedError:
            logger.warning("Browser connection lost, resetting state")
            self._reset_state()
            return False
        except Exception as e:
            error_str = str(e).lower()
            if "disconnect" in error_str or "closed" in error_str or "connection" in error_str:
                logger.warning(f"Browser connection lost: {e}")
                self._reset_state()
                return False
            # Other errors don't necessarily mean browser is disconnected
            return True

    def _reset_state(self) -> None:
        """Reset internal state when browser is disconnected/closed"""
        self._browser = None
        self._page = None
        self._is_running = False
        logger.debug("Browser state has been reset")

    @property
    def page(self) -> Optional[ChromiumPage]:
        """Get the current page"""
        return self._page

    def set_callbacks(
        self,
        on_page_load: Optional[Callable[[str], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None
    ) -> None:
        """
        Set callback functions for browser events

        Args:
            on_page_load: Called when a page finishes loading
            on_error: Called when an error occurs
        """
        self._on_page_load = on_page_load
        self._on_error = on_error

    def _create_options(self, user_data_path: Optional[Path] = None) -> ChromiumOptions:
        """
        Create ChromiumOptions with anti-detection settings

        Args:
            user_data_path: Optional path for user data directory

        Returns:
            Configured ChromiumOptions
        """
        co = ChromiumOptions()

        # Use system Edge browser if configured, otherwise use Chrome
        if self.config.browser.use_system_edge:
            # Try to find Edge browser path
            edge_paths = [
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            ]
            for edge_path in edge_paths:
                if Path(edge_path).exists():
                    co.set_browser_path(edge_path)
                    logger.info(f"Using Edge browser: {edge_path}")
                    break
        else:
            # Use Chrome (DrissionPage default)
            logger.info("Using Chrome browser (default)")

        # Set user data directory for session persistence
        if user_data_path:
            co.set_user_data_path(str(user_data_path))
            logger.debug(f"User data path: {user_data_path}")

        # DrissionPage 4.x: Auto-assign port to avoid connection issues
        # IMPORTANT: Must be called AFTER set_user_data_path() because
        # set_user_data_path() internally sets _auto_port = False
        co.auto_port(True)

        # Window settings
        co.set_argument('--window-size=1280,800')

        # Headless mode (if configured)
        if self.config.browser.headless:
            co.headless(True)

        # DrissionPage handles anti-detection automatically
        # DO NOT set custom User-Agent or other fingerprint-altering options

        return co

    def start(self, user_data_path: Optional[Union[str, Path]] = None, email: Optional[str] = None) -> ChromiumPage:
        """
        Start browser and create a new page

        Args:
            user_data_path: Optional path for user data directory (for session persistence)
            email: Optional email (kept for API compatibility, not used)

        Returns:
            The created ChromiumPage instance

        Raises:
            BrowserError: If browser fails to start
        """
        log_operation_start("Browser startup")

        try:
            # Convert to Path if string
            if user_data_path:
                self._user_data_path = Path(user_data_path) if isinstance(user_data_path, str) else user_data_path
            else:
                # Use default user data path
                project_root = Config.get_project_root()
                self._user_data_path = project_root / "data" / "browser_profile"
                self._user_data_path.mkdir(parents=True, exist_ok=True)

            # Create options
            options = self._create_options(self._user_data_path)

            # Initialize Chromium browser
            self._browser = Chromium(options)
            self._page = self._browser.latest_tab

            self._is_running = True

            browser_type = "Edge" if self.config.browser.use_system_edge else "Chrome"
            log_operation_success("Browser startup", f"Using {browser_type}")

            return self._page

        except Exception as e:
            error = BrowserError(
                f"Failed to start browser: {str(e)}",
                original_error=e
            )
            log_operation_error("Browser startup", e)
            if self._on_error:
                self._on_error(error)
            raise error

    def stop(self) -> None:
        """Stop browser and cleanup resources"""
        log_operation_start("Browser shutdown")

        try:
            if self._browser:
                self._browser.quit()
                self._browser = None

            self._page = None
            self._is_running = False
            log_operation_success("Browser shutdown")

        except Exception as e:
            logger.warning(f"Error during browser shutdown: {e}")
            self._is_running = False

    def get_user_data_path(self) -> Optional[Path]:
        """
        Get the current user data path (for session management)

        Returns:
            Path to user data directory, or None if not set
        """
        return self._user_data_path

    def navigate(self, url: str, wait_load: bool = True) -> bool:
        """
        Navigate to a URL

        Args:
            url: Target URL
            wait_load: Wait for page to load completely

        Returns:
            True if navigation succeeded
        """
        if not self._page:
            raise BrowserError("Browser not started")

        try:
            log_operation_start("Navigation", url)

            self._page.get(url)

            if wait_load:
                # Wait for page to be ready
                self._page.wait.doc_loaded()

            if self._on_page_load:
                self._on_page_load(self._page.url)

            log_operation_success("Navigation", url)
            return True

        except Exception as e:
            log_operation_error("Navigation", e, url)
            return False

    def take_screenshot(
        self,
        name: str = "screenshot",
        full_page: bool = False
    ) -> Optional[Path]:
        """
        Take a screenshot of the current page

        Args:
            name: Screenshot filename (without extension)
            full_page: Whether to capture full page

        Returns:
            Path to saved screenshot, or None if failed
        """
        if not self._page:
            return None

        try:
            # Create screenshots directory
            project_root = Config.get_project_root()
            screenshots_dir = project_root / "data" / "screenshots"
            screenshots_dir.mkdir(parents=True, exist_ok=True)

            # Generate filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{name}_{timestamp}.png"
            filepath = screenshots_dir / filename

            # Take screenshot
            self._page.get_screenshot(path=str(filepath), full_page=full_page)
            logger.debug(f"Screenshot saved: {filepath}")
            return filepath

        except Exception as e:
            logger.warning(f"Failed to take screenshot: {e}")
            return None

    def wait_for_url_change(
        self,
        current_url: str,
        timeout: float = 30.0
    ) -> str:
        """
        Wait for URL to change from current

        Args:
            current_url: Current URL to wait for change from
            timeout: Timeout in seconds

        Returns:
            New URL after change

        Raises:
            BrowserError: If browser is closed or disconnected
            TimeoutError: If URL doesn't change within timeout
        """
        if not self._page:
            raise BrowserError("Browser not started")

        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                if not self._is_running:
                    raise BrowserError("Browser was closed")
                if self._page.url != current_url:
                    return self._page.url
            except PageDisconnectedError:
                raise BrowserError("Browser was closed")
            except Exception as e:
                error_str = str(e).lower()
                if "disconnect" in error_str or "closed" in error_str:
                    raise BrowserError("Browser was closed")
                raise
            time.sleep(0.5)

        raise TimeoutError(f"URL did not change within {timeout}s")

    def wait_for_element(
        self,
        locator: str,
        timeout: float = 10.0
    ) -> bool:
        """
        Wait for an element to appear

        Args:
            locator: Element locator (DrissionPage format)
            timeout: Timeout in seconds

        Returns:
            True if element found, False if timeout
        """
        if not self._page:
            raise BrowserError("Browser not started")

        try:
            ele = self._page.ele(locator, timeout=timeout)
            return ele is not None
        except ElementNotFoundError:
            return False
        except Exception:
            return False

    def find_element(
        self,
        locator: str,
        timeout: float = 10.0
    ):
        """
        Find an element on the page

        Args:
            locator: Element locator (DrissionPage format)
            timeout: Timeout in seconds

        Returns:
            Element if found, None otherwise
        """
        if not self._page:
            raise BrowserError("Browser not started")

        try:
            return self._page.ele(locator, timeout=timeout)
        except ElementNotFoundError:
            return None
        except Exception:
            return None

    @contextmanager
    def managed_session(self, user_data_path: Optional[Path] = None):
        """
        Context manager for managed browser session

        Usage:
            with browser_manager.managed_session() as page:
                page.get("https://example.com")

        Args:
            user_data_path: Optional user data path for session

        Yields:
            ChromiumPage instance
        """
        try:
            page = self.start(user_data_path)
            yield page
        finally:
            self.stop()


# Singleton instance
_browser_manager: Optional[BrowserManager] = None


def get_browser_manager() -> BrowserManager:
    """Get the singleton browser manager instance"""
    global _browser_manager
    if _browser_manager is None:
        _browser_manager = BrowserManager()
    return _browser_manager


def run_with_browser(
    func: Callable,
    user_data_path: Optional[Path] = None
):
    """
    Helper to run a function with a managed browser session

    Args:
        func: Function that accepts a ChromiumPage instance
        user_data_path: Optional user data path

    Returns:
        Result of the function
    """
    manager = get_browser_manager()
    with manager.managed_session(user_data_path) as page:
        return func(page)
