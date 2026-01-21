"""
Login Frame Module
Session management and login controls with multi-account support

支持全自动登录（账号 + 密码 + 2FA密钥）
集成多账号管理功能

Refactored to use theme factory functions (Requirements: 2.1, 2.2, 2.4, 10.1, 10.3)
"""

import customtkinter as ctk
from typing import Optional, Callable, List
import threading

from ..theme import (
    COLORS, FONTS, SPACING,
    create_frame, create_button, create_entry, create_label,
    get_theme_config
)
from ..widgets.account_list_panel import AccountListPanel
from ..widgets.add_account_dialog import AddAccountDialog
from ..widgets.confirm_dialog import DeleteAccountDialog, SwitchConfirmDialog
from ..accessibility import FocusIndicatorMixin, set_accessible_name
from ...automation.browser import BrowserManager, get_browser_manager
from ...automation.session import SessionManager, get_session_manager
from ...automation.google_auth import GoogleAuthStateMachine, AuthState, ChallengeType
from ...automation.credentials import get_credentials_manager
from ...automation.account_manager import AccountManager, get_account_manager
from ...models.account import Account
from ...utils.config import Config
from ...utils.logger import get_logger

logger = get_logger(__name__)


class LoginFrame(ctk.CTkFrame):
    """
    Login and session management frame with multi-account support

    Features:
    - Multi-account selection and management
    - Full auto-login with email, password, and TOTP secret
    - Session status display
    - Login/logout controls
    - Collapsible design (Requirements: 2.4)
    """

    def __init__(
        self,
        parent,
        config: Optional[Config] = None,
        on_login_success: Optional[Callable[[str], None]] = None,
        on_logout: Optional[Callable[[], None]] = None
    ):
        """
        Initialize login frame

        Args:
            parent: Parent widget
            config: Application configuration
            on_login_success: Callback when login succeeds (email)
            on_logout: Callback when logout occurs
        """
        # Use factory function for card-style frame
        theme = get_theme_config()
        super().__init__(
            parent,
            corner_radius=theme.corner_radius["card"],
            fg_color=theme.colors["surface"],
            border_width=1,
            border_color=theme.colors["border"]
        )

        self.config = config or Config.get_instance()
        self._on_login_success = on_login_success
        self._on_logout = on_logout

        # State
        self._is_logged_in = False
        self._current_email: Optional[str] = None
        self._is_expanded = True
        self._auth_in_progress = False
        self._pending_refresh_email: Optional[str] = None  # For refresh after login

        # Managers
        self._browser_manager: Optional[BrowserManager] = None
        self._session_manager: Optional[SessionManager] = None
        self._account_manager: Optional[AccountManager] = None
        self._auth_machine: Optional[GoogleAuthStateMachine] = None

        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)  # Account list panel can expand

        # Create UI components
        self._create_header()
        self._create_account_selector()
        self._create_content()

        # Initialize account manager and check for existing session
        self.after(500, self._initialize_accounts)

    def _create_header(self) -> None:
        """Create collapsible header with toggle functionality"""
        theme = get_theme_config()
        
        # Header frame using factory function
        header_frame = create_frame(self, variant="default")
        header_frame.grid(
            row=0, column=0, 
            sticky="ew", 
            padx=theme.spacing["md"], 
            pady=theme.spacing["sm"]
        )
        header_frame.grid_columnconfigure(1, weight=1)

        # Section icon and title - clickable for collapse/expand
        self.header_title = create_label(
            header_frame,
            variant="heading_small",
            text="▼ 账号连接",
            cursor="hand2"
        )
        self.header_title.grid(row=0, column=0, sticky="w")
        self.header_title.bind("<Button-1>", lambda e: self.toggle_expand())

        # Status badge
        self.status_badge = create_label(
            header_frame,
            variant="secondary",
            text=""
        )
        self.status_badge.grid(row=0, column=2, sticky="e")

    def _create_account_selector(self) -> None:
        """Create account list panel (Requirements: 2.1)"""
        theme = get_theme_config()
        
        self.account_list_panel = AccountListPanel(
            self,
            accounts=[],
            current_email=None,
            items_per_page=5,
            on_account_select=self._on_account_select,
            on_add_click=self._on_add_account_click,
            on_delete_click=self._on_delete_account,
            on_refresh_click=self._on_refresh_account_family_info
        )
        self.account_list_panel.grid(
            row=1, column=0, 
            sticky="nsew", 
            padx=theme.spacing["md"], 
            pady=(0, theme.spacing["sm"])
        )

    def _create_content(self) -> None:
        """Create main content area with status display (Requirements: 2.2)"""
        theme = get_theme_config()
        
        # Content frame using factory function
        self.content_frame = create_frame(self, variant="default")
        self.content_frame.grid(
            row=2, column=0, 
            sticky="ew", 
            padx=theme.spacing["md"], 
            pady=(0, theme.spacing["md"])
        )
        self.content_frame.grid_columnconfigure(0, weight=1)

        # Hidden entries for credential storage (used internally)
        self.email_entry = ctk.CTkEntry(self.content_frame)
        self.password_entry = ctk.CTkEntry(self.content_frame)
        self.totp_entry = ctk.CTkEntry(self.content_frame)
        self.totp_visible = False
        self.save_creds_var = ctk.BooleanVar(value=True)
        
        # Hidden login/logout buttons (functionality triggered from account list)
        self.login_button = ctk.CTkButton(self.content_frame, text="登录")
        self.logout_button = ctk.CTkButton(self.content_frame, text="退出")

        # Status message
        self.status_message = create_label(
            self.content_frame,
            variant="secondary",
            text=""
        )
        self.status_message.grid(
            row=0, column=0, 
            sticky="w", 
            pady=(theme.spacing["xs"], 0)
        )

    def _toggle_totp_visibility(self) -> None:
        """Toggle TOTP secret visibility (no-op, kept for compatibility)"""
        pass

    def toggle_expand(self) -> None:
        """
        Toggle content visibility with smooth transition (Requirements: 2.4)
        
        Alternates between expanded and collapsed states.
        Visual representation matches internal state.
        Includes optional animation for smoother UX.
        """
        self._is_expanded = not self._is_expanded
        self._apply_expand_state(animate=True)

    def _apply_expand_state(self, animate: bool = False) -> None:
        """
        Apply the current expand/collapse state to UI
        
        Args:
            animate: Whether to animate the transition (optional enhancement)
        """
        if self._is_expanded:
            # Expand: show content
            self.header_title.configure(text="▼ 账号连接")
            if animate:
                # Animate expansion with fade-in effect
                self._animate_expand()
            else:
                self.account_list_panel.grid()
                self.content_frame.grid()
        else:
            # Collapse: hide content
            self.header_title.configure(text="▶ 账号连接")
            if animate:
                # Animate collapse with fade-out effect
                self._animate_collapse()
            else:
                self.account_list_panel.grid_remove()
                self.content_frame.grid_remove()

    def _animate_expand(self) -> None:
        """Animate panel expansion with smooth transition"""
        # Show panels immediately (animation is optional enhancement)
        self.account_list_panel.grid()
        self.content_frame.grid()
        
        # Optional: Could add opacity animation here if CTk supports it
        # For now, we use immediate show which is clean and responsive

    def _animate_collapse(self) -> None:
        """Animate panel collapse with smooth transition"""
        # Hide panels immediately (animation is optional enhancement)
        self.account_list_panel.grid_remove()
        self.content_frame.grid_remove()
        
        # Optional: Could add opacity animation here if CTk supports it
        # For now, we use immediate hide which is clean and responsive

    def expand(self) -> None:
        """
        Expand the panel to show all content
        
        Public method for programmatic control.
        """
        if not self._is_expanded:
            self._is_expanded = True
            self._apply_expand_state(animate=False)

    def collapse(self) -> None:
        """
        Collapse the panel to save screen space
        
        Public method for programmatic control.
        """
        if self._is_expanded:
            self._is_expanded = False
            self._apply_expand_state(animate=False)

    def is_expanded(self) -> bool:
        """Return current expanded state"""
        return self._is_expanded

    def set_expanded(self, expanded: bool) -> None:
        """
        Set the expanded state directly
        
        Args:
            expanded: True to expand, False to collapse
        """
        if expanded != self._is_expanded:
            self._is_expanded = expanded
            self._apply_expand_state(animate=False)

    def _initialize_accounts(self) -> None:
        """Initialize account manager and load saved accounts"""
        try:
            self._account_manager = get_account_manager()
            self._session_manager = get_session_manager()

            # Load accounts with family info
            accounts = self._account_manager.list_accounts_with_family_info()
            self.account_list_panel.set_accounts(accounts)

            # Check for current account
            current_email = self._account_manager.get_current_account()
            if current_email:
                self._load_account_credentials(current_email)
                self.account_list_panel.set_current_account(current_email)

                # Check if session is valid
                if self._account_manager.has_valid_session(current_email):
                    self._update_status(f"发现已保存的会话: {current_email}", "info")
            elif accounts:
                # Use first account
                first_email = accounts[0].email
                self._load_account_credentials(first_email)
                self.account_list_panel.set_current_account(first_email)

        except Exception as e:
            logger.warning(f"Could not initialize accounts: {e}")

    def _load_account_credentials(self, email: str) -> None:
        """Load credentials for an account into the form"""
        try:
            creds_manager = get_credentials_manager()
            credential = creds_manager.load_credential(email)
            if credential:
                self.email_entry.delete(0, "end")
                self.email_entry.insert(0, credential.email)
                self.password_entry.delete(0, "end")
                self.password_entry.insert(0, credential.password)
                if credential.totp_secret:
                    self.totp_entry.delete(0, "end")
                    self.totp_entry.insert(0, credential.totp_secret)
                else:
                    self.totp_entry.delete(0, "end")
        except Exception as e:
            logger.warning(f"Could not load credentials: {e}")

    def _refresh_accounts(self) -> None:
        """Refresh account list from manager"""
        if self._account_manager:
            accounts = self._account_manager.list_accounts_with_family_info()
            self.account_list_panel.set_accounts(accounts)

    # ===== Account Selection Callbacks =====

    def _on_account_select(self, email: str) -> None:
        """Handle account selection from list panel (Requirements: 2.2)"""
        if email == self._current_email:
            return

        # Check if operation in progress
        if self._auth_in_progress or (self._browser_manager and self._browser_manager.is_running):
            # Show confirmation dialog
            SwitchConfirmDialog(
                self,
                email=email,
                on_confirm=lambda _: self._do_switch_account(email),
                on_cancel=lambda: self.account_list_panel.set_current_account(self._current_email)
            )
        else:
            self._do_switch_account(email)

    def _do_switch_account(self, email: str) -> None:
        """Actually perform account switch"""
        theme = get_theme_config()
        
        if self._account_manager:
            result = self._account_manager.switch_account(email, self._browser_manager)
            if result.success:
                self._load_account_credentials(email)
                self._current_email = email

                if result.needs_login:
                    self._update_status(f"已切换到 {email}，正在登录...", "info")
                    self._is_logged_in = False
                    self.status_badge.configure(
                        text="", 
                        text_color=theme.colors["text_secondary"]
                    )
                    self._refresh_accounts()
                    # Auto-start login with saved credentials
                    self._auto_login_current_account()
                else:
                    self._update_status(f"已切换到 {email}，会话有效", "success")
                    self.status_badge.configure(
                        text="✅ 已连接", 
                        text_color=theme.colors["success"]
                    )
                    self._refresh_accounts()
            else:
                self._update_status(f"切换失败: {result.error_message}", "error")

    def _auto_login_current_account(self) -> None:
        """Auto login with current account's saved credentials"""
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        totp_secret = self.totp_entry.get().strip()
        
        if email and password:
            self._start_login(email, password, totp_secret if totp_secret else None)
        else:
            self._update_status("账号信息不完整，请重新添加账号", "error")

    def _on_add_account_click(self) -> None:
        """Handle add account button click"""
        AddAccountDialog(
            self,
            on_submit=self._on_add_account_submit
        )

    def _on_refresh_account_family_info(self, email: str) -> None:
        """Handle refresh family info button click"""
        if not self._account_manager:
            return

        self._update_status(f"正在刷新 {email} 的家庭组信息...", "info")

        # Check if browser is running
        if self._browser_manager and self._browser_manager.is_running:
            self._do_refresh_family_info(email)
        else:
            # Browser not running, need to start it first
            # Load credentials and start login process
            self._update_status(f"正在启动浏览器...", "info")
            self._load_account_credentials(email)
            self._current_email = email
            self.account_list_panel.set_current_account(email)
            
            # Start login with callback to refresh after success
            self._pending_refresh_email = email
            self._auto_login_current_account()

    def _do_refresh_family_info(self, email: str) -> None:
        """Actually perform the family info refresh"""
        from ...automation.family_manager import FamilyManager
        family_manager = FamilyManager(self._browser_manager)

        def on_family_info_updated(updated_email: str, family_info):
            """Callback when family info is updated"""
            if family_info:
                self._update_status(f"已更新 {updated_email} 家庭组信息", "success")
            else:
                self._update_status(f"获取家庭组信息失败", "warning")
            self._refresh_accounts()

        self._account_manager.refresh_family_info_async(
            email,
            family_manager,
            callback=lambda e, info: self.after(0, lambda: on_family_info_updated(e, info))
        )

    def _on_add_account_submit(
        self,
        email: str,
        password: str,
        totp_secret: Optional[str],
        login_now: bool
    ) -> None:
        """Handle add account dialog submission"""
        if self._account_manager:
            success = self._account_manager.add_account(email, password, totp_secret)
            if success:
                self._refresh_accounts()
                self._update_status(f"账号 {email} 已添加", "success")

                if login_now:
                    self._do_switch_account(email)
                    self._start_login(email, password, totp_secret)
            else:
                self._update_status("添加账号失败", "error")

    def _on_delete_account(self, email: str) -> None:
        """Handle delete account request"""
        DeleteAccountDialog(
            self,
            email=email,
            on_confirm=lambda delete_session: self._do_delete_account(email, delete_session)
        )

    def _do_delete_account(self, email: str, delete_session: bool) -> None:
        """Actually delete account"""
        if self._account_manager:
            success = self._account_manager.remove_account(email, remove_session=delete_session)
            if success:
                self._refresh_accounts()
                self._update_status(f"账号 {email} 已删除", "info")

                # If deleted current account, switch to first available
                if email == self._current_email:
                    accounts = self._account_manager.list_accounts()
                    if accounts:
                        self._do_switch_account(accounts[0].email)
                    else:
                        self._current_email = None
                        self.email_entry.delete(0, "end")
                        self.password_entry.delete(0, "end")
                        self.totp_entry.delete(0, "end")
            else:
                self._update_status("删除账号失败", "error")

    # ===== Login/Logout =====

    def _on_login_click(self) -> None:
        """Handle login button click"""
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        totp_secret = self.totp_entry.get().strip()

        if not email:
            self._update_status("请输入邮箱地址", "error")
            return

        if "@" not in email:
            self._update_status("请输入有效的邮箱地址", "error")
            return

        if not password:
            self._update_status("请输入密码", "error")
            return

        # Save credentials if checkbox is checked
        if self.save_creds_var.get() and self._account_manager:
            self._account_manager.add_account(email, password, totp_secret if totp_secret else None)
            self._refresh_accounts()

        self._start_login(email, password, totp_secret if totp_secret else None)

    def _start_login(self, email: str, password: str, totp_secret: Optional[str] = None) -> None:
        """Start login process"""
        if self._auth_in_progress:
            return

        self._auth_in_progress = True
        self._update_status("正在启动浏览器...", "info")
        self._set_inputs_enabled(False)
        self.account_list_panel.set_enabled(False)

        # Run login in background thread
        def login_thread():
            try:
                # Initialize managers
                self._browser_manager = get_browser_manager()
                self._session_manager = get_session_manager()
                self._auth_machine = GoogleAuthStateMachine(
                    self._browser_manager,
                    self._session_manager,
                    config=self.config
                )

                # Set callbacks
                self._auth_machine.set_callbacks(
                    on_state_change=lambda s: self.after(0, lambda state=s: self._on_auth_state_change(state)),
                    on_need_manual_login=lambda: self.after(0, self._on_need_manual_login),
                    on_challenge_detected=lambda c: self.after(0, lambda challenge=c: self._on_challenge_detected(challenge))
                )

                # Perform authentication (synchronous DrissionPage API)
                result = self._auth_machine.authenticate(
                    email=email,
                    password=password,
                    totp_secret=totp_secret,
                    auto_login=True
                )

                # Handle result on main thread
                self.after(0, lambda r=result: self._on_auth_complete(r))

            except Exception as ex:
                error_msg = str(ex)
                logger.error(f"Login error: {error_msg}")
                self.after(0, lambda msg=error_msg: self._on_auth_error(msg))

        thread = threading.Thread(target=login_thread, daemon=True)
        thread.start()

    def _set_inputs_enabled(self, enabled: bool) -> None:
        """Enable/disable all input fields"""
        state = "normal" if enabled else "disabled"
        self.email_entry.configure(state=state)
        self.password_entry.configure(state=state)
        self.totp_entry.configure(state=state)
        self.login_button.configure(state=state)

    def _on_auth_state_change(self, state: AuthState) -> None:
        """Handle auth state changes"""
        state_messages = {
            AuthState.CHECKING_SESSION: "正在检查会话...",
            AuthState.SESSION_VALID: "会话有效",
            AuthState.SESSION_INVALID: "会话已过期，开始登录...",
            AuthState.ENTERING_EMAIL: "正在输入邮箱...",
            AuthState.ENTERING_PASSWORD: "正在输入密码...",
            AuthState.ENTERING_TOTP: "正在输入验证码...",
            AuthState.WAITING_MANUAL_LOGIN: "请在浏览器中完成登录...",
            AuthState.DETECTING_CHALLENGE: "检测验证类型...",
            AuthState.LOGIN_SUCCESS: "登录成功!",
            AuthState.LOGIN_FAILED: "登录失败",
        }

        message = state_messages.get(state, "")
        if message:
            self._update_status(message, "info")

    def _on_need_manual_login(self) -> None:
        """Handle manual login needed"""
        self._update_status("请在弹出的浏览器窗口中完成登录", "warning")

    def _on_challenge_detected(self, challenge: ChallengeType) -> None:
        """Handle challenge detection"""
        challenge_messages = {
            ChallengeType.CAPTCHA: "请完成人机验证",
            ChallengeType.PHONE_VERIFY: "请完成手机验证",
            ChallengeType.DEVICE_PROMPT: "请在手机上确认登录",
            ChallengeType.SECURITY_KEY: "请使用安全密钥验证",
            ChallengeType.TOTP: "请输入两步验证码（如未配置2FA密钥）",
        }

        message = challenge_messages.get(challenge, "请完成验证")
        self._update_status(message, "warning")

    def _on_auth_complete(self, result) -> None:
        """Handle authentication completion"""
        theme = get_theme_config()
        
        self._auth_in_progress = False
        self.account_list_panel.set_enabled(True)

        if result.success:
            self._is_logged_in = True
            self._current_email = result.email

            # Set current account in manager
            if self._account_manager:
                self._account_manager.set_current_account(result.email)
                self._refresh_accounts()

            self._update_status(f"已登录: {result.email}", "success")
            self.status_badge.configure(
                text="✅ 已连接", 
                text_color=theme.colors["success"]
            )

            # Hide credential inputs, show logout
            self.email_entry.configure(state="disabled")
            self.password_entry.configure(state="disabled")
            self.totp_entry.configure(state="disabled")
            self.login_button.grid_remove()
            self.logout_button.grid()

            # Notify parent
            if self._on_login_success:
                self._on_login_success(result.email)

            # Check if there's a pending refresh request
            if hasattr(self, '_pending_refresh_email') and self._pending_refresh_email:
                pending_email = self._pending_refresh_email
                self._pending_refresh_email = None
                # Delay refresh to ensure browser is fully ready
                self.after(500, lambda: self._do_refresh_family_info(pending_email))

        else:
            self._update_status(result.error_message or "登录失败", "error")
            self._set_inputs_enabled(True)
            # Clear pending refresh on failure
            if hasattr(self, '_pending_refresh_email'):
                self._pending_refresh_email = None

    def _on_auth_error(self, error: str) -> None:
        """Handle authentication error"""
        self._auth_in_progress = False
        self.account_list_panel.set_enabled(True)
        self._update_status(f"错误: {error}", "error")
        self._set_inputs_enabled(True)

    def _on_logout_click(self) -> None:
        """Handle logout button click"""
        if self._auth_machine:
            # Run logout in background (synchronous but may take time)
            def logout_thread():
                try:
                    self._auth_machine.logout()
                except Exception as e:
                    logger.warning(f"Logout error: {e}")

                self.after(0, self._on_logout_complete)

            thread = threading.Thread(target=logout_thread, daemon=True)
            thread.start()
        else:
            self._on_logout_complete()

    def _on_logout_complete(self) -> None:
        """Handle logout completion"""
        theme = get_theme_config()
        
        self._is_logged_in = False

        # Invalidate session if manager available
        if self._account_manager and self._current_email:
            self._account_manager.invalidate_session(self._current_email)
            self._refresh_accounts()

        self._update_status("已退出登录", "info")
        self.status_badge.configure(
            text="", 
            text_color=theme.colors["text_secondary"]
        )

        # Update UI state
        self._set_inputs_enabled(True)
        self.account_list_panel.set_enabled(True)
        self.logout_button.grid_remove()
        self.login_button.grid()

        # Notify parent
        if self._on_logout:
            self._on_logout()

    def _update_status(self, message: str, level: str = "info") -> None:
        """Update status message with appropriate color"""
        theme = get_theme_config()
        
        colors = {
            "info": theme.colors["text_secondary"],
            "success": theme.colors["success"],
            "warning": theme.colors["warning"],
            "error": theme.colors["error"],
        }
        self.status_message.configure(
            text=message,
            text_color=colors.get(level, theme.colors["text_secondary"])
        )

    # ===== Public Methods =====

    def set_enabled(self, enabled: bool) -> None:
        """Enable/disable the frame"""
        if not self._is_logged_in:
            self._set_inputs_enabled(enabled)
            self.account_list_panel.set_enabled(enabled)

    def get_browser_manager(self) -> Optional[BrowserManager]:
        """Get the browser manager instance"""
        return self._browser_manager

    def is_logged_in(self) -> bool:
        """Check if currently logged in"""
        return self._is_logged_in

    def get_current_email(self) -> Optional[str]:
        """Get current logged-in email"""
        return self._current_email

    def get_account_manager(self) -> Optional[AccountManager]:
        """Get the account manager instance"""
        return self._account_manager
