"""
Google Authentication State Machine
Manages the login flow with session-first strategy

使用 DrissionPage 同步 API，支持全自动登录
集成行为模拟系统，提供人类化的输入和延迟模式
"""

import time
from enum import Enum, auto
from typing import Optional, Callable
from dataclasses import dataclass

from DrissionPage import ChromiumPage
from DrissionPage.errors import ElementNotFoundError, PageDisconnectedError

from .browser import BrowserManager
from .session import SessionManager, get_session_manager
from .credentials import CredentialsManager, get_credentials_manager, Credential
from .locators.login_page import LoginPageLocators
from .spoofers.behavior import HumanDelay, TypingSimulator
from ..utils.config import Config
from ..utils.logger import get_logger, log_operation_start, log_operation_success, log_operation_error

logger = get_logger(__name__)


class AuthState(Enum):
    """Authentication state machine states"""
    INIT = auto()                    # Initial state
    CHECKING_SESSION = auto()        # Checking for valid session
    SESSION_VALID = auto()           # Session is valid
    SESSION_INVALID = auto()         # No valid session
    ENTERING_EMAIL = auto()          # Entering email
    ENTERING_PASSWORD = auto()       # Entering password
    ENTERING_TOTP = auto()           # Entering TOTP code
    WAITING_MANUAL_LOGIN = auto()    # Waiting for user to login manually
    DETECTING_CHALLENGE = auto()     # Detecting 2FA/challenge type
    CHALLENGE_DETECTED = auto()      # Challenge requires user action
    LOGIN_SUCCESS = auto()           # Login successful
    LOGIN_FAILED = auto()            # Login failed
    LOGGED_IN = auto()               # Final logged-in state


class ChallengeType(Enum):
    """Types of authentication challenges"""
    NONE = "none"
    CAPTCHA = "captcha"
    PHONE_VERIFY = "phone_verify"
    DEVICE_PROMPT = "device_prompt"
    SECURITY_KEY = "security_key"
    TOTP = "totp"
    UNKNOWN = "unknown"


@dataclass
class AuthResult:
    """Result of authentication attempt"""
    success: bool
    state: AuthState
    email: Optional[str] = None
    challenge_type: Optional[ChallengeType] = None
    error_message: Optional[str] = None


class GoogleAuthStateMachine:
    """
    Google Authentication State Machine

    Implements session-first login strategy with auto-login support:
    1. Check for existing valid session (browser profile)
    2. If valid, use session directly
    3. If invalid and credentials available, auto-login
    4. Detect login success and save session metadata
    """

    # URLs to check for logged-in state
    CHECK_URLS = [
        "https://myaccount.google.com",
        "https://accounts.google.com",
    ]

    def __init__(
        self,
        browser_manager: BrowserManager,
        session_manager: Optional[SessionManager] = None,
        credentials_manager: Optional[CredentialsManager] = None,
        config: Optional[Config] = None
    ):
        """
        Initialize auth state machine

        Args:
            browser_manager: Browser manager instance
            session_manager: Session manager (uses default if not provided)
            credentials_manager: Credentials manager (uses default if not provided)
            config: Application config (uses default if not provided)
        """
        self.browser = browser_manager
        self.session = session_manager or get_session_manager()
        self.credentials = credentials_manager or get_credentials_manager()
        self.config = config or Config.get_instance()

        self._state = AuthState.INIT
        self._current_email: Optional[str] = None
        self._challenge_type: Optional[ChallengeType] = None

        # Behavior simulation modules (for login flow only)
        self._human_delay: Optional[HumanDelay] = None
        self._typing_simulator: Optional[TypingSimulator] = None
        self._init_behavior_modules()

        # Callbacks
        self._on_state_change: Optional[Callable[[AuthState], None]] = None
        self._on_need_manual_login: Optional[Callable[[], None]] = None
        self._on_challenge_detected: Optional[Callable[[ChallengeType], None]] = None

    def _init_behavior_modules(self) -> None:
        """Initialize behavior simulation modules from config"""
        if self.config.behavior.enabled:
            self._human_delay = HumanDelay.from_config(self.config.behavior)
            self._typing_simulator = TypingSimulator.from_config(self.config.behavior)
            logger.debug("Behavior simulation modules initialized")
        else:
            self._human_delay = None
            self._typing_simulator = None
            logger.debug("Behavior simulation disabled")

    @property
    def state(self) -> AuthState:
        """Current authentication state"""
        return self._state

    @property
    def is_logged_in(self) -> bool:
        """Check if currently logged in"""
        return self._state == AuthState.LOGGED_IN

    def set_callbacks(
        self,
        on_state_change: Optional[Callable[[AuthState], None]] = None,
        on_need_manual_login: Optional[Callable[[], None]] = None,
        on_challenge_detected: Optional[Callable[[ChallengeType], None]] = None
    ) -> None:
        """Set callback functions for state changes"""
        self._on_state_change = on_state_change
        self._on_need_manual_login = on_need_manual_login
        self._on_challenge_detected = on_challenge_detected

    def _set_state(self, new_state: AuthState) -> None:
        """Update state and notify callbacks"""
        old_state = self._state
        self._state = new_state
        logger.debug(f"Auth state: {old_state.name} → {new_state.name}")

        if self._on_state_change:
            self._on_state_change(new_state)

    def _human_wait(self, multiplier: float = 1.0) -> None:
        """
        Execute a human-like delay.

        Uses behavior simulation if enabled, otherwise falls back to fixed delay.
        """
        if self._human_delay:
            self._human_delay.wait_sync(multiplier)
        else:
            time.sleep(2 * multiplier)

    def _thinking_pause(self) -> None:
        """Execute a longer 'thinking' pause before sensitive operations"""
        if self._human_delay:
            self._human_delay.thinking_pause_sync()
        else:
            time.sleep(3)

    def _type_text(self, element, text: str) -> None:
        """
        Type text with human-like timing.

        Uses behavior simulation if enabled, otherwise uses direct input.
        """
        if self._typing_simulator:
            self._typing_simulator.type_text_sync(element, text)
        else:
            element.input(text)

    def save_credentials(
        self,
        email: str,
        password: str,
        totp_secret: Optional[str] = None
    ) -> bool:
        """
        Save login credentials for an account

        Args:
            email: Google account email
            password: Account password
            totp_secret: Optional TOTP secret (Base32 encoded)

        Returns:
            True if saved successfully
        """
        return self.credentials.save_credential(email, password, totp_secret)

    def authenticate(
        self,
        email: str,
        password: Optional[str] = None,
        totp_secret: Optional[str] = None,
        auto_login: bool = True
    ) -> AuthResult:
        """
        Perform authentication with session-first strategy

        Args:
            email: Google account email
            password: Account password (optional if saved)
            totp_secret: TOTP secret (optional if saved)
            auto_login: Whether to attempt auto-login

        Returns:
            AuthResult with success status and details
        """
        self._current_email = email
        log_operation_start("Authentication", email)

        # Save credentials if provided
        if password:
            self.credentials.save_credential(email, password, totp_secret)

        # Step 1: Check for existing session
        self._set_state(AuthState.CHECKING_SESSION)

        if self.session.has_valid_session(email):
            logger.info("Valid session found, attempting to restore")

            # Get profile path for this email
            profile_path = self.session.get_profile_path(email)

            try:
                # Start browser with session profile
                self.browser.start(user_data_path=profile_path)

                # Navigate to check login status
                self.browser.navigate("https://myaccount.google.com")

                # Verify session is still valid
                if self._verify_logged_in():
                    self._set_state(AuthState.LOGGED_IN)
                    self.session.update_last_used(email)
                    log_operation_success("Authentication", "Session restored")
                    return AuthResult(
                        success=True,
                        state=AuthState.LOGGED_IN,
                        email=email
                    )
                else:
                    logger.info("Session expired, need to login")
                    self.session.invalidate_session(email)

            except PageDisconnectedError:
                logger.warning("Browser disconnected during session restore")
                self.browser._reset_state()

            except Exception as e:
                error_str = str(e).lower()
                if "disconnect" in error_str or "closed" in error_str or "connection" in error_str:
                    logger.warning(f"Browser connection lost during session restore: {e}")
                    self.browser._reset_state()
                else:
                    logger.warning(f"Failed to restore session: {e}")

        # Step 2: No valid session - attempt auto-login or manual login
        self._set_state(AuthState.SESSION_INVALID)

        if auto_login:
            credential = self.credentials.load_credential(email)
            if credential and credential.password:
                return self._auto_login(email, credential)

        return self._start_manual_login_flow(email)

    def _auto_login(self, email: str, credential: Credential) -> AuthResult:
        """
        Perform automatic login with credentials

        Args:
            email: Google account email
            credential: Stored credential object

        Returns:
            AuthResult
        """
        logger.info(f"Starting auto-login for {email}")

        try:
            # Ensure browser is started with fingerprint for this email
            if not self.browser.is_running:
                profile_path = self.session.get_profile_path(email)
                self.browser.start(user_data_path=profile_path, email=email)

            page = self.browser.page
            if not page:
                return AuthResult(
                    success=False,
                    state=AuthState.LOGIN_FAILED,
                    error_message="Browser page not available"
                )

            # Navigate to login page
            page.get(LoginPageLocators.LOGIN_URL)
            self._human_wait()  # Human-like delay after page load

            # Step 1: Enter email
            self._set_state(AuthState.ENTERING_EMAIL)
            if not self._enter_email(page, email):
                return AuthResult(
                    success=False,
                    state=AuthState.LOGIN_FAILED,
                    email=email,
                    error_message="Failed to enter email"
                )

            # Click next
            if not self._click_next_button(page, "email"):
                return AuthResult(
                    success=False,
                    state=AuthState.LOGIN_FAILED,
                    email=email,
                    error_message="Failed to click next after email"
                )

            self._human_wait()  # Wait for password page to load

            # Step 2: Enter password
            self._set_state(AuthState.ENTERING_PASSWORD)
            if not self._enter_password(page, credential.password):
                # Check if we hit a challenge
                challenge = self._detect_challenge()
                if challenge != ChallengeType.NONE:
                    return self._handle_challenge_fallback(email, challenge)
                return AuthResult(
                    success=False,
                    state=AuthState.LOGIN_FAILED,
                    email=email,
                    error_message="Failed to enter password"
                )

            # Click next
            if not self._click_next_button(page, "password"):
                return AuthResult(
                    success=False,
                    state=AuthState.LOGIN_FAILED,
                    email=email,
                    error_message="Failed to click next after password"
                )

            self._human_wait()  # Wait for next page

            # Step 3: Check for TOTP or other challenges
            challenge = self._detect_challenge()

            if challenge == ChallengeType.TOTP:
                self._set_state(AuthState.ENTERING_TOTP)

                # Generate and enter TOTP code
                totp_code = credential.get_totp_code()
                if totp_code:
                    if self._enter_totp(page, totp_code):
                        if not self._click_next_button(page, "totp"):
                            return AuthResult(
                                success=False,
                                state=AuthState.LOGIN_FAILED,
                                email=email,
                                error_message="Failed to submit TOTP"
                            )
                        self._human_wait()  # Wait after TOTP submission
                    else:
                        return self._handle_challenge_fallback(email, challenge)
                else:
                    # No TOTP secret, need manual intervention
                    return self._handle_challenge_fallback(email, challenge)

            elif challenge != ChallengeType.NONE:
                # Other challenge types need manual intervention
                return self._handle_challenge_fallback(email, challenge)

            # Wait and verify login success
            for _ in range(10):  # Wait up to 10 seconds
                if self._verify_logged_in():
                    self._set_state(AuthState.LOGIN_SUCCESS)
                    self.session.save_session_metadata(email)
                    self.credentials.update_last_used(email)
                    self._set_state(AuthState.LOGGED_IN)
                    log_operation_success("Authentication", "Auto-login complete")
                    return AuthResult(
                        success=True,
                        state=AuthState.LOGGED_IN,
                        email=email
                    )
                time.sleep(1)

            # Check if there's a new challenge
            challenge = self._detect_challenge()
            if challenge != ChallengeType.NONE:
                return self._handle_challenge_fallback(email, challenge)

            # Login might have failed
            self._set_state(AuthState.LOGIN_FAILED)
            return AuthResult(
                success=False,
                state=AuthState.LOGIN_FAILED,
                email=email,
                error_message="Could not verify login success"
            )

        except PageDisconnectedError:
            # Browser was closed by user - reset browser state
            logger.warning("Browser disconnected during auto-login")
            self.browser._reset_state()
            self._set_state(AuthState.LOGIN_FAILED)
            return AuthResult(
                success=False,
                state=AuthState.LOGIN_FAILED,
                email=email,
                error_message="Browser was closed"
            )

        except Exception as e:
            # Check if it's a connection error
            error_str = str(e).lower()
            if "disconnect" in error_str or "closed" in error_str or "connection" in error_str:
                logger.warning(f"Browser connection lost during auto-login: {e}")
                self.browser._reset_state()
                self._set_state(AuthState.LOGIN_FAILED)
                return AuthResult(
                    success=False,
                    state=AuthState.LOGIN_FAILED,
                    email=email,
                    error_message="Browser connection lost"
                )
            logger.error(f"Auto-login error: {e}")
            self._set_state(AuthState.LOGIN_FAILED)
            return AuthResult(
                success=False,
                state=AuthState.LOGIN_FAILED,
                email=email,
                error_message=str(e)
            )

    def _enter_email(self, page: ChromiumPage, email: str) -> bool:
        """Enter email in the login form with human-like typing"""
        for selector in LoginPageLocators.EMAIL_INPUT.all_selectors():
            try:
                ele = page.ele(selector, timeout=5)
                if ele:
                    ele.clear()
                    self._type_text(ele, email)  # Human-like typing
                    logger.debug(f"Email entered: {email}")
                    return True
            except ElementNotFoundError:
                continue
            except Exception as e:
                logger.debug(f"Email input error with {selector}: {e}")
                continue
        return False

    def _enter_password(self, page: ChromiumPage, password: str) -> bool:
        """Enter password in the login form with human-like typing"""
        # Add thinking pause before entering password (sensitive operation)
        self._thinking_pause()

        for selector in LoginPageLocators.PASSWORD_INPUT.all_selectors():
            try:
                ele = page.ele(selector, timeout=5)
                if ele:
                    ele.clear()
                    self._type_text(ele, password)  # Human-like typing
                    logger.debug("Password entered")
                    return True
            except ElementNotFoundError:
                continue
            except Exception as e:
                logger.debug(f"Password input error with {selector}: {e}")
                continue
        return False

    def _enter_totp(self, page: ChromiumPage, code: str) -> bool:
        """Enter TOTP code with human-like typing"""
        for selector in LoginPageLocators.TOTP_INPUT.all_selectors():
            try:
                ele = page.ele(selector, timeout=5)
                if ele:
                    ele.clear()
                    self._type_text(ele, code)  # Human-like typing
                    logger.debug("TOTP code entered")
                    return True
            except ElementNotFoundError:
                continue
            except Exception as e:
                logger.debug(f"TOTP input error with {selector}: {e}")
                continue
        return False

    def _click_next_button(self, page: ChromiumPage, stage: str) -> bool:
        """Click the next/submit button"""
        button_map = {
            "email": LoginPageLocators.EMAIL_NEXT_BUTTON,
            "password": LoginPageLocators.PASSWORD_NEXT_BUTTON,
            "totp": LoginPageLocators.TOTP_NEXT_BUTTON,
        }

        locator = button_map.get(stage)
        if not locator:
            return False

        for selector in locator.all_selectors():
            try:
                ele = page.ele(selector, timeout=3)
                if ele:
                    ele.click()
                    logger.debug(f"Clicked {stage} next button")
                    return True
            except ElementNotFoundError:
                continue
            except Exception as e:
                logger.debug(f"Button click error with {selector}: {e}")
                continue
        return False

    def _handle_challenge_fallback(self, email: str, challenge: ChallengeType) -> AuthResult:
        """Handle challenges by falling back to manual login monitoring"""
        logger.info(f"Challenge detected: {challenge.value}, waiting for manual resolution")

        self._challenge_type = challenge
        self._set_state(AuthState.CHALLENGE_DETECTED)

        if self._on_challenge_detected:
            self._on_challenge_detected(challenge)

        # Wait for user to complete challenge manually
        return self._wait_for_login_completion(email)

    def _start_manual_login_flow(self, email: str) -> AuthResult:
        """
        Start manual login flow

        Opens browser to Google login page and waits for user to complete login
        """
        self._set_state(AuthState.WAITING_MANUAL_LOGIN)

        # Notify that manual login is needed
        if self._on_need_manual_login:
            self._on_need_manual_login()

        try:
            # Ensure browser is started (with new profile for this email)
            if not self.browser.is_running:
                profile_path = self.session.get_profile_path(email)
                self.browser.start(user_data_path=profile_path)

            # Navigate to login page
            page = self.browser.page
            if page:
                page.get(LoginPageLocators.LOGIN_URL)

                # If email input is visible, pre-fill it
                try:
                    email_input = page.ele(LoginPageLocators.EMAIL_INPUT.primary, timeout=2)
                    if email_input:
                        email_input.input(email)
                        logger.info(f"Pre-filled email: {email}")
                except ElementNotFoundError:
                    pass
                except Exception:
                    pass

            # Wait for login completion
            return self._wait_for_login_completion(email)

        except Exception as e:
            self._set_state(AuthState.LOGIN_FAILED)
            return AuthResult(
                success=False,
                state=AuthState.LOGIN_FAILED,
                email=email,
                error_message=str(e)
            )

    def _wait_for_login_completion(
        self,
        email: str,
        timeout: float = 300.0,  # 5 minutes
        stop_event=None  # Optional stop event for cancellation
    ) -> AuthResult:
        """
        Wait for user to complete manual login

        Monitors page state to detect:
        - Successful login (redirected to myaccount)
        - Challenges (captcha, 2FA, etc.)
        - Errors
        - Browser disconnection

        Args:
            email: Expected email
            timeout: Maximum wait time in seconds
            stop_event: Optional threading.Event for cancellation

        Returns:
            AuthResult
        """
        page = self.browser.page
        if not page:
            return AuthResult(
                success=False,
                state=AuthState.LOGIN_FAILED,
                error_message="Browser page not available"
            )

        start_time = time.time()
        check_interval = 1.0  # seconds

        while True:
            # Check for cancellation request
            if stop_event and stop_event.is_set():
                self._set_state(AuthState.LOGIN_FAILED)
                return AuthResult(
                    success=False,
                    state=AuthState.LOGIN_FAILED,
                    error_message="Login cancelled"
                )

            elapsed = time.time() - start_time
            if elapsed > timeout:
                self._set_state(AuthState.LOGIN_FAILED)
                return AuthResult(
                    success=False,
                    state=AuthState.LOGIN_FAILED,
                    error_message="Login timeout"
                )

            try:
                # Check if browser is still connected
                if not self.browser.is_running:
                    self._set_state(AuthState.LOGIN_FAILED)
                    return AuthResult(
                        success=False,
                        state=AuthState.LOGIN_FAILED,
                        error_message="Browser was closed"
                    )

                # Check for successful login
                if self._verify_logged_in():
                    self._set_state(AuthState.LOGIN_SUCCESS)

                    # Save session metadata
                    self.session.save_session_metadata(email)
                    logger.info("Session metadata saved successfully")

                    self._set_state(AuthState.LOGGED_IN)
                    log_operation_success("Authentication", "Login complete")
                    return AuthResult(
                        success=True,
                        state=AuthState.LOGGED_IN,
                        email=email
                    )

                # Check for challenges
                challenge = self._detect_challenge()
                if challenge != ChallengeType.NONE and self._state != AuthState.CHALLENGE_DETECTED:
                    self._challenge_type = challenge
                    self._set_state(AuthState.CHALLENGE_DETECTED)

                    if self._on_challenge_detected:
                        self._on_challenge_detected(challenge)

                    logger.info(f"Challenge detected: {challenge.value}")

            except PageDisconnectedError:
                # Browser was closed by user - reset browser state
                logger.warning("Browser disconnected - user closed the browser")
                self.browser._reset_state()
                self._set_state(AuthState.LOGIN_FAILED)
                return AuthResult(
                    success=False,
                    state=AuthState.LOGIN_FAILED,
                    error_message="Browser was closed"
                )

            except Exception as e:
                # Check if it's a connection error
                error_str = str(e).lower()
                if "disconnect" in error_str or "closed" in error_str or "connection" in error_str:
                    logger.warning(f"Browser connection lost: {e}")
                    self.browser._reset_state()
                    self._set_state(AuthState.LOGIN_FAILED)
                    return AuthResult(
                        success=False,
                        state=AuthState.LOGIN_FAILED,
                        error_message="Browser connection lost"
                    )
                logger.debug(f"Page check error: {e}")

            time.sleep(check_interval)

    def _verify_logged_in(self) -> bool:
        """
        Verify if currently logged in

        Checks current URL and page content for logged-in indicators
        """
        page = self.browser.page
        if not page:
            return False

        try:
            current_url = page.url

            # Check URL patterns
            for check_url in self.CHECK_URLS:
                if check_url in current_url:
                    # Additional verification - look for avatar/account indicator
                    for selector in LoginPageLocators.LOGGED_IN_AVATAR.all_selectors():
                        try:
                            ele = page.ele(selector, timeout=2)
                            if ele:
                                return True
                        except ElementNotFoundError:
                            continue
                        except Exception:
                            continue

                    # Check MyAccount header
                    for selector in LoginPageLocators.MYACCOUNT_HEADER.all_selectors():
                        try:
                            ele = page.ele(selector, timeout=2)
                            if ele:
                                return True
                        except ElementNotFoundError:
                            continue
                        except Exception:
                            continue

            return False

        except Exception:
            return False

    def _detect_challenge(self) -> ChallengeType:
        """
        Detect current authentication challenge type

        Returns:
            ChallengeType detected, or NONE if no challenge
        """
        page = self.browser.page
        if not page:
            return ChallengeType.NONE

        try:
            # Check for TOTP input
            for selector in LoginPageLocators.TOTP_INPUT.all_selectors():
                try:
                    ele = page.ele(selector, timeout=0.5)
                    if ele:
                        return ChallengeType.TOTP
                except ElementNotFoundError:
                    continue
                except Exception:
                    continue

            # Check for CAPTCHA
            for selector in LoginPageLocators.CAPTCHA_FRAME.all_selectors():
                try:
                    ele = page.ele(selector, timeout=0.5)
                    if ele:
                        return ChallengeType.CAPTCHA
                except ElementNotFoundError:
                    continue
                except Exception:
                    continue

            # Check for phone verification
            for selector in LoginPageLocators.PHONE_VERIFICATION.all_selectors():
                try:
                    ele = page.ele(selector, timeout=0.5)
                    if ele:
                        return ChallengeType.PHONE_VERIFY
                except ElementNotFoundError:
                    continue
                except Exception:
                    continue

            # Check for device prompt
            for selector in LoginPageLocators.DEVICE_PROMPT.all_selectors():
                try:
                    ele = page.ele(selector, timeout=0.5)
                    if ele:
                        return ChallengeType.DEVICE_PROMPT
                except ElementNotFoundError:
                    continue
                except Exception:
                    continue

            # Check for security key
            for selector in LoginPageLocators.SECURITY_KEY.all_selectors():
                try:
                    ele = page.ele(selector, timeout=0.5)
                    if ele:
                        return ChallengeType.SECURITY_KEY
                except ElementNotFoundError:
                    continue
                except Exception:
                    continue

            return ChallengeType.NONE

        except Exception:
            return ChallengeType.UNKNOWN

    def logout(self) -> bool:
        """
        Logout and clear session

        Returns:
            True if logout successful
        """
        if self._current_email:
            self.session.delete_session(self._current_email)

        self._set_state(AuthState.INIT)
        self._current_email = None

        if self.browser.is_running:
            self.browser.stop()

        log_operation_success("Logout")
        return True

    def get_state_description(self) -> str:
        """Get human-readable state description"""
        descriptions = {
            AuthState.INIT: "Initializing...",
            AuthState.CHECKING_SESSION: "Checking for existing session...",
            AuthState.SESSION_VALID: "Session valid",
            AuthState.SESSION_INVALID: "Session invalid or expired",
            AuthState.ENTERING_EMAIL: "Entering email...",
            AuthState.ENTERING_PASSWORD: "Entering password...",
            AuthState.ENTERING_TOTP: "Entering 2FA code...",
            AuthState.WAITING_MANUAL_LOGIN: "Waiting for manual login...",
            AuthState.DETECTING_CHALLENGE: "Detecting verification challenge...",
            AuthState.CHALLENGE_DETECTED: f"Challenge detected: {self._challenge_type.value if self._challenge_type else 'unknown'}",
            AuthState.LOGIN_SUCCESS: "Login successful!",
            AuthState.LOGIN_FAILED: "Login failed",
            AuthState.LOGGED_IN: "Logged in",
        }
        return descriptions.get(self._state, "Unknown state")
