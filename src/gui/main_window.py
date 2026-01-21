"""
Main Window Module
Refactored main application window with three-zone layout.

Layout Structure:
┌─────────────────────────────────────────────────────────────┐
│                    HeaderBar (状态栏 + 标题)                  │
├─────────────────────────────────────────────────────────────┤
│                    ContentArea (主内容区)                     │
│  ┌──────────────────┬────────────────────────────────────┐  │
│  │   LoginPanel     │      OperationPanel                │  │
│  │   (账号管理)      │      (成员操作 + 进度)              │  │
│  └──────────────────┴────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────┤
│                    LogPanel (日志区域)                        │
└─────────────────────────────────────────────────────────────┘

Requirements: 1.1, 1.2, 1.3, 7.1, 7.2, 7.3, 9.1, 9.2, 9.3, 10.1, 10.3, 10.4
"""

import customtkinter as ctk
from typing import Optional, Callable, List

from .theme import (
    COLORS, FONTS, SPACING,
    create_frame, create_label, create_progressbar,
    get_theme_config
)
from .frames.login_frame import LoginFrame
from .frames.operation_panel import OperationPanel
from .frames.log_frame import LogFrame
from .models.app_state import AppState, UIConfig, ConnectionState, OperationState
from .workers import WorkerThread
from .accessibility import (
    KeyboardNavigationManager,
    set_accessible_name,
    set_accessible_description,
    setup_tab_order,
    make_focusable
)
from ..utils.config import Config
from ..utils.logger import get_logger, set_gui_log_callback

logger = get_logger(__name__)


# ===== Layout Constants =====

# Default proportions for responsive layout
HEADER_HEIGHT = 60
LOG_PANEL_MIN_HEIGHT = 150
CONTENT_AREA_MIN_HEIGHT = 300

# Layout weight ratios
CONTENT_WEIGHT = 3
LOG_WEIGHT = 2


class MainWindow(ctk.CTkFrame):
    """
    Main application window content with three-zone layout.

    Layout (Requirements: 1.1):
    ┌─────────────────────────────────────┐
    │  HeaderBar (Title + Status)         │  <- Fixed height
    ├─────────────────────────────────────┤
    │  ContentArea                        │  <- Expandable (weight: 3)
    │  ┌─────────────┬───────────────────┐│
    │  │ LoginPanel  │ OperationPanel    ││
    │  │ (collapsible)                   ││
    │  └─────────────┴───────────────────┘│
    ├─────────────────────────────────────┤
    │  LogPanel (Operation Log)           │  <- Expandable (weight: 2)
    └─────────────────────────────────────┘

    State Management (Requirements: 9.1, 9.2, 9.3):
    - Centralized AppState with listener pattern
    - Login/logout state propagation to dependent components
    - Operation state management

    Requirements: 1.1, 1.3, 9.1, 9.2, 9.3
    """

    def __init__(self, parent, config: Optional[Config] = None):
        """
        Initialize main window.

        Args:
            parent: Parent widget
            config: Application configuration
        """
        theme = get_theme_config()
        super().__init__(parent, fg_color="transparent")

        self.config = config or Config.get_instance()

        # State (Requirements: 9.1, 9.2)
        self._state = AppState()
        
        # Register state change listener for propagation (Requirements: 9.3)
        self._state.add_listener(self._on_state_change)
        
        # State change callbacks for external listeners
        self._state_listeners: List[Callable[[AppState], None]] = []

        # Worker thread for background operations
        self.worker = WorkerThread(parent)

        # Store reference to parent for window operations
        self._parent = parent

        # Configure main grid layout (Requirements: 1.1)
        # Three rows: HeaderBar, ContentArea, LogPanel
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0, minsize=HEADER_HEIGHT)  # HeaderBar - fixed
        self.grid_rowconfigure(1, weight=CONTENT_WEIGHT, minsize=CONTENT_AREA_MIN_HEIGHT)  # ContentArea - expandable
        self.grid_rowconfigure(2, weight=LOG_WEIGHT, minsize=LOG_PANEL_MIN_HEIGHT)  # LogPanel - expandable

        # Create UI components in order
        self._create_header_bar()
        self._create_content_area()
        self._create_log_panel()

        # Setup log callback
        set_gui_log_callback(self._on_log_message)

        # Bind resize event for responsive layout (Requirements: 1.2, 7.1, 7.2)
        self.bind("<Configure>", self._on_configure)

        # Track last size for resize detection
        self._last_width = 0
        self._last_height = 0

        # Setup keyboard navigation and accessibility (Requirements: 10.1, 10.3, 10.4)
        self._setup_keyboard_navigation()
        self._setup_semantic_labels()

    def _create_header_bar(self) -> None:
        """
        Create header bar with title and status indicator.
        
        Requirements: 1.1
        """
        theme = get_theme_config()
        
        # HeaderBar frame
        self.header_bar = create_frame(self, variant="default")
        self.header_bar.grid(
            row=0, column=0,
            sticky="ew",
            padx=SPACING["lg"],
            pady=(SPACING["lg"], SPACING["md"])
        )
        self.header_bar.grid_columnconfigure(1, weight=1)

        # Left side: Title with icon
        title_frame = create_frame(self.header_bar, variant="default")
        title_frame.grid(row=0, column=0, sticky="w")

        title_icon = create_label(
            title_frame,
            variant="heading_large",
            text="🏠"
        )
        title_icon.grid(row=0, column=0, padx=(0, SPACING["sm"]))

        title_label = create_label(
            title_frame,
            variant="heading",
            text=self.config.app.name
        )
        title_label.grid(row=0, column=1)

        # Right side: Status indicator
        status_frame = create_frame(self.header_bar, variant="default")
        status_frame.grid(row=0, column=2, sticky="e")

        self.status_label = create_label(
            status_frame,
            variant="secondary",
            text="状态: ○ 未连接"
        )
        self.status_label.grid(row=0, column=0)

    def _create_content_area(self) -> None:
        """
        Create main content area with LoginPanel and OperationPanel.
        
        Requirements: 1.1, 1.3
        """
        theme = get_theme_config()
        
        # ContentArea frame
        self.content_area = create_frame(self, variant="default")
        self.content_area.grid(
            row=1, column=0,
            sticky="nsew",
            padx=SPACING["lg"],
            pady=(0, SPACING["md"])
        )
        
        # Configure content area grid for side-by-side layout
        self.content_area.grid_columnconfigure(0, weight=1, minsize=280)  # LoginPanel
        self.content_area.grid_columnconfigure(1, weight=2, minsize=400)  # OperationPanel
        self.content_area.grid_rowconfigure(0, weight=1)

        # LoginPanel (left side, collapsible)
        self.login_panel = LoginFrame(
            self.content_area,
            config=self.config,
            on_login_success=self._on_login_success,
            on_logout=self._on_logout
        )
        self.login_panel.grid(
            row=0, column=0,
            sticky="nsew",
            padx=(0, SPACING["md"]),
            pady=0
        )

        # OperationPanel (right side)
        self.operation_panel = OperationPanel(
            self.content_area,
            config=self.config,
            on_start=self._on_start_operation,
            on_stop=self._on_stop_operation
        )
        self.operation_panel.grid(
            row=0, column=1,
            sticky="nsew",
            padx=0,
            pady=0
        )

        # Initially disabled until logged in
        self.operation_panel.set_enabled(False)

    def _create_log_panel(self) -> None:
        """
        Create log panel at the bottom.
        
        Requirements: 1.1
        """
        # LogPanel
        self.log_panel = LogFrame(self, config=self.config)
        self.log_panel.grid(
            row=2, column=0,
            sticky="nsew",
            padx=SPACING["lg"],
            pady=(0, SPACING["lg"])
        )

    # ===== Responsive Layout (Requirements: 1.2, 7.1, 7.2) =====

    def _on_configure(self, event) -> None:
        """
        Handle window resize events for responsive layout.
        
        Adjusts component proportions based on window size.
        
        Requirements: 1.2, 7.1, 7.2
        """
        # Only process if this is the main window frame being resized
        if event.widget != self:
            return
            
        width = event.width
        height = event.height
        
        # Skip if size hasn't changed significantly (avoid excessive updates)
        if abs(width - self._last_width) < 10 and abs(height - self._last_height) < 10:
            return
            
        self._last_width = width
        self._last_height = height
        
        # Adjust layout based on window size
        self._adjust_layout_for_size(width, height)

    def _adjust_layout_for_size(self, width: int, height: int) -> None:
        """
        Adjust layout proportions based on window dimensions.
        
        Requirements: 7.1, 7.2
        
        Args:
            width: Current window width
            height: Current window height
        """
        theme = get_theme_config()
        
        # Narrow window: Stack panels vertically or collapse login panel
        if width < 700:
            # Collapse login panel to save space
            if hasattr(self, 'login_panel') and self.login_panel.is_expanded():
                # Don't auto-collapse, but adjust weights
                self.content_area.grid_columnconfigure(0, weight=1, minsize=200)
                self.content_area.grid_columnconfigure(1, weight=1, minsize=200)
        else:
            # Normal layout
            self.content_area.grid_columnconfigure(0, weight=1, minsize=280)
            self.content_area.grid_columnconfigure(1, weight=2, minsize=400)
        
        # Short window: Reduce log panel weight
        if height < 600:
            self.grid_rowconfigure(1, weight=4, minsize=200)  # More weight to content
            self.grid_rowconfigure(2, weight=1, minsize=100)  # Less weight to log
        else:
            # Normal proportions
            self.grid_rowconfigure(1, weight=CONTENT_WEIGHT, minsize=CONTENT_AREA_MIN_HEIGHT)
            self.grid_rowconfigure(2, weight=LOG_WEIGHT, minsize=LOG_PANEL_MIN_HEIGHT)

    # ===== Keyboard Navigation (Requirements: 10.1, 10.3) =====

    def _setup_keyboard_navigation(self) -> None:
        """
        Setup keyboard navigation between major UI sections.
        
        Configures Tab order and section navigation for accessibility.
        
        Requirements: 10.1, 10.3
        """
        # Initialize keyboard navigation manager
        self._nav_manager = KeyboardNavigationManager(self._parent)
        
        # Register major sections in logical navigation order
        # Order: LoginPanel -> OperationPanel -> LogPanel
        
        # Register LoginPanel with email entry as focusable child
        if hasattr(self, 'login_panel') and hasattr(self.login_panel, 'email_entry'):
            self._nav_manager.register_section(
                self.login_panel,
                name="账号连接",
                focusable_child=self.login_panel.email_entry
            )
        
        # Register OperationPanel with email textbox as focusable child
        if hasattr(self, 'operation_panel') and hasattr(self.operation_panel, 'email_textbox'):
            self._nav_manager.register_section(
                self.operation_panel,
                name="成员管理",
                focusable_child=self.operation_panel.email_textbox
            )
        
        # Register LogPanel with search entry as focusable child
        if hasattr(self, 'log_panel') and hasattr(self.log_panel, 'search_entry'):
            self._nav_manager.register_section(
                self.log_panel,
                name="操作日志",
                focusable_child=self.log_panel.search_entry
            )
        
        # Setup Tab order within each panel
        self._setup_login_panel_tab_order()
        self._setup_operation_panel_tab_order()
        self._setup_log_panel_tab_order()
        
        # Make panels focusable
        make_focusable(self.login_panel)
        make_focusable(self.operation_panel)
        make_focusable(self.log_panel)

    def _setup_login_panel_tab_order(self) -> None:
        """Setup Tab order within LoginPanel."""
        if not hasattr(self, 'login_panel'):
            return
        
        lp = self.login_panel
        widgets = []
        
        # Collect focusable widgets in order
        if hasattr(lp, 'email_entry'):
            widgets.append(lp.email_entry)
        if hasattr(lp, 'password_entry'):
            widgets.append(lp.password_entry)
        if hasattr(lp, 'totp_entry'):
            widgets.append(lp.totp_entry)
        if hasattr(lp, 'login_button'):
            widgets.append(lp.login_button)
        if hasattr(lp, 'logout_button'):
            widgets.append(lp.logout_button)
        
        if widgets:
            setup_tab_order(widgets)

    def _setup_operation_panel_tab_order(self) -> None:
        """Setup Tab order within OperationPanel."""
        if not hasattr(self, 'operation_panel'):
            return
        
        op = self.operation_panel
        widgets = []
        
        # Collect focusable widgets in order
        if hasattr(op, 'email_textbox'):
            widgets.append(op.email_textbox)
        if hasattr(op, 'import_button'):
            widgets.append(op.import_button)
        if hasattr(op, 'clear_button'):
            widgets.append(op.clear_button)
        if hasattr(op, 'start_button'):
            widgets.append(op.start_button)
        if hasattr(op, 'stop_button'):
            widgets.append(op.stop_button)
        
        if widgets:
            setup_tab_order(widgets)

    def _setup_log_panel_tab_order(self) -> None:
        """Setup Tab order within LogPanel."""
        if not hasattr(self, 'log_panel'):
            return
        
        lp = self.log_panel
        widgets = []
        
        # Collect focusable widgets in order
        if hasattr(lp, 'filter_dropdown'):
            widgets.append(lp.filter_dropdown)
        if hasattr(lp, 'search_entry'):
            widgets.append(lp.search_entry)
        if hasattr(lp, 'clear_button'):
            widgets.append(lp.clear_button)
        
        if widgets:
            setup_tab_order(widgets)

    # ===== Semantic Labels (Requirements: 10.4) =====

    def _setup_semantic_labels(self) -> None:
        """
        Setup semantic labels for screen reader compatibility.
        
        Assigns accessible names and descriptions to major components.
        
        Requirements: 10.4
        """
        # Main window
        set_accessible_name(self, "Google Family Manager 主窗口")
        set_accessible_description(self, "管理 Google 家庭组成员的应用程序主界面")
        
        # Header bar
        if hasattr(self, 'header_bar'):
            set_accessible_name(self.header_bar, "标题栏")
            set_accessible_description(self.header_bar, "显示应用标题和连接状态")
        
        if hasattr(self, 'status_label'):
            set_accessible_name(self.status_label, "连接状态")
            set_accessible_description(self.status_label, "显示当前账号连接状态")
        
        # Login panel
        if hasattr(self, 'login_panel'):
            set_accessible_name(self.login_panel, "账号连接面板")
            set_accessible_description(self.login_panel, "管理 Google 账号登录和切换")
            
            # Login panel child widgets
            lp = self.login_panel
            if hasattr(lp, 'email_entry'):
                set_accessible_name(lp.email_entry, "Google 邮箱输入框")
            if hasattr(lp, 'password_entry'):
                set_accessible_name(lp.password_entry, "密码输入框")
            if hasattr(lp, 'totp_entry'):
                set_accessible_name(lp.totp_entry, "两步验证密钥输入框")
            if hasattr(lp, 'login_button'):
                set_accessible_name(lp.login_button, "登录按钮")
            if hasattr(lp, 'logout_button'):
                set_accessible_name(lp.logout_button, "退出登录按钮")
        
        # Operation panel
        if hasattr(self, 'operation_panel'):
            set_accessible_name(self.operation_panel, "成员管理面板")
            set_accessible_description(self.operation_panel, "添加家庭组成员和管理批量操作")
            
            # Operation panel child widgets
            op = self.operation_panel
            if hasattr(op, 'email_textbox'):
                set_accessible_name(op.email_textbox, "邮箱列表输入区")
                set_accessible_description(op.email_textbox, "输入要添加的成员邮箱，每行一个")
            if hasattr(op, 'import_button'):
                set_accessible_name(op.import_button, "从文件导入按钮")
            if hasattr(op, 'clear_button'):
                set_accessible_name(op.clear_button, "清空列表按钮")
            if hasattr(op, 'start_button'):
                set_accessible_name(op.start_button, "开始添加按钮")
            if hasattr(op, 'stop_button'):
                set_accessible_name(op.stop_button, "停止操作按钮")
        
        # Log panel
        if hasattr(self, 'log_panel'):
            set_accessible_name(self.log_panel, "操作日志面板")
            set_accessible_description(self.log_panel, "显示操作进度和结果日志")
            
            # Log panel child widgets
            lp = self.log_panel
            if hasattr(lp, 'filter_dropdown'):
                set_accessible_name(lp.filter_dropdown, "日志级别过滤器")
            if hasattr(lp, 'search_entry'):
                set_accessible_name(lp.search_entry, "日志搜索框")
            if hasattr(lp, 'clear_button'):
                set_accessible_name(lp.clear_button, "清空日志按钮")
            if hasattr(lp, 'log_textbox'):
                set_accessible_name(lp.log_textbox, "日志显示区域")

    # ===== State Management (Requirements: 9.2, 9.3) =====

    def _on_state_change(self, state: AppState) -> None:
        """
        Handle state changes and propagate to dependent components.
        
        This is the central state change handler that ensures all
        dependent components are updated when state changes.
        
        Requirements: 9.2, 9.3
        
        Args:
            state: The updated application state
        """
        # Update status display based on connection state
        self._update_status_display()
        
        # Propagate to external listeners
        for listener in self._state_listeners:
            try:
                listener(state)
            except Exception as e:
                logger.warning(f"State listener error: {e}")

    def _update_status_display(self) -> None:
        """
        Update the status label based on current state.
        
        Requirements: 2.3
        """
        theme = get_theme_config()
        
        if self._state.is_connected and self._state.current_email:
            display_email = self._state.current_email.split("@")[0]
            self.status_label.configure(
                text=f"状态: ● {display_email}",
                text_color=theme.colors["success"]
            )
        else:
            self.status_label.configure(
                text="状态: ○ 未连接",
                text_color=theme.colors["text_secondary"]
            )

    def add_state_listener(self, listener: Callable[[AppState], None]) -> None:
        """
        Add an external state change listener.
        
        Args:
            listener: Callback function that receives the updated state
        """
        if listener not in self._state_listeners:
            self._state_listeners.append(listener)

    def remove_state_listener(self, listener: Callable[[AppState], None]) -> None:
        """
        Remove an external state change listener.
        
        Args:
            listener: The listener to remove
        """
        if listener in self._state_listeners:
            self._state_listeners.remove(listener)

    # ===== Callbacks =====

    def _on_login_success(self, email: str) -> None:
        """
        Handle successful login.
        
        Updates state and propagates to dependent components.
        State propagation happens automatically via the listener pattern.
        
        Requirements: 2.3, 9.3
        """
        # Update state - this triggers _on_state_change automatically
        self._state.set_connected(email)

        # Enable operation panel (Requirements: 9.3 - state propagation)
        self.operation_panel.set_enabled(True)

        logger.info(f"Login successful: {email}")

    def _on_logout(self) -> None:
        """
        Handle logout.
        
        Updates state and propagates to dependent components.
        State propagation happens automatically via the listener pattern.
        
        Requirements: 2.3, 9.3
        """
        # Update state - this triggers _on_state_change automatically
        self._state.set_disconnected()

        # Disable operation panel (Requirements: 9.3 - state propagation)
        self.operation_panel.set_enabled(False)

        logger.info("Logged out")

    def _on_start_operation(self) -> None:
        """Handle start of batch operation."""
        self._state.start_operation()
        self.login_panel.set_enabled(False)

    def _on_stop_operation(self) -> None:
        """Handle stop of batch operation."""
        self._state.stop_operation()
        self.login_panel.set_enabled(True)

    def _on_log_message(self, message: str) -> None:
        """Handle log message for display."""
        if self.log_panel:
            self.log_panel.add_log(message)

    # ===== Public Methods =====

    def update_progress(self, current: int, total: int) -> None:
        """
        Update progress display.

        Args:
            current: Current progress
            total: Total items
        """
        self._state.update_progress(current, total)
        
        # Delegate to operation panel's progress display
        if hasattr(self, 'operation_panel'):
            self.operation_panel.update_progress(current, total)

    def reset_progress(self) -> None:
        """Reset progress display."""
        self._state.reset_progress()
        
        if hasattr(self, 'operation_panel'):
            self.operation_panel.reset()

    def update_connection_status(self, connected: bool, email: str = None) -> None:
        """
        Update connection status display.
        
        Args:
            connected: Whether connected
            email: Connected account email
        """
        if connected and email:
            self._state.set_connected(email)
        else:
            self._state.set_disconnected()

    def stop_all_operations(self) -> None:
        """Stop all running operations."""
        if hasattr(self, 'operation_panel'):
            self.operation_panel.stop_operation()
        self.worker.stop()
        self._state.stop_operation()

    def is_connected(self) -> bool:
        """Check if logged in."""
        return self._state.is_connected

    def get_current_email(self) -> Optional[str]:
        """Get current logged in email."""
        return self._state.current_email

    def get_state(self) -> AppState:
        """
        Get the current application state.
        
        Returns:
            A copy of the current AppState
        """
        return self._state.copy()

    def can_start_operation(self) -> bool:
        """
        Check if an operation can be started.
        
        Returns:
            True if connected and no operation running
        """
        return self._state.can_start_operation()

    # ===== Component Access Properties =====

    @property
    def login_frame(self) -> LoginFrame:
        """
        Get login panel (alias for backward compatibility).
        
        Returns:
            LoginFrame instance
        """
        return self.login_panel

    @property
    def member_frame(self) -> OperationPanel:
        """
        Get operation panel (alias for backward compatibility with MemberFrame).
        
        Returns:
            OperationPanel instance
        """
        return self.operation_panel

    @property
    def log_frame(self) -> LogFrame:
        """
        Get log panel (alias for backward compatibility).
        
        Returns:
            LogFrame instance
        """
        return self.log_panel

