"""
Operation Panel Module
Refactored member management and batch operation controls.

This module implements the OperationPanel component as specified in the design document,
replacing the original MemberFrame with improved layout and theme factory functions.

Requirements: 3.1, 3.3, 6.1, 6.2, 6.3, 10.1, 10.3
"""

import customtkinter as ctk
from typing import Optional, Callable, List, Tuple
from tkinter import filedialog
import asyncio
import threading
from enum import Enum, auto

from ..theme import (
    create_button, create_entry, create_frame, create_label, create_textbox,
    get_theme_config, get_switch_style, SPACING
)
from ..widgets.progress_display import ProgressDisplay
from ..accessibility import FocusIndicatorMixin, set_accessible_name
from ...automation.browser import get_browser_manager
from ...automation.family_manager import FamilyManager
from ...models.member import Member, parse_email_list, load_emails_from_file
from ...models.result import OperationResult, BatchOperationResult
from ...utils.config import Config
from ...utils.email_validator import validate_email, parse_email_list as parse_emails_validated
from ...utils.logger import get_logger

logger = get_logger(__name__)


class OperationState(Enum):
    """Operation state enumeration for control button states."""
    IDLE = auto()
    RUNNING = auto()
    COMPLETED = auto()


class OperationPanel(ctk.CTkFrame):
    """
    Operation panel for member management and batch operations.
    
    Features:
    - Email list input (text area or file import)
    - Operation controls (start/stop) with proper state management
    - Progress display with percentage and counts
    - Options (headless mode, delay settings)
    
    Requirements: 3.1, 3.3
    """

    def __init__(
        self,
        parent,
        config: Optional[Config] = None,
        on_start: Optional[Callable[[], None]] = None,
        on_stop: Optional[Callable[[], None]] = None
    ):
        """
        Initialize operation panel.
        
        Args:
            parent: Parent widget
            config: Application configuration
            on_start: Callback when operation starts
            on_stop: Callback when operation stops
        """
        theme = get_theme_config()
        super().__init__(
            parent,
            corner_radius=theme.corner_radius["card"],
            fg_color=theme.colors["surface"],
            border_width=1,
            border_color=theme.colors["border"]
        )
        
        self.config = config or Config.get_instance()
        self._on_start = on_start
        self._on_stop = on_stop
        
        # State
        self._members: List[Member] = []
        self._state = OperationState.IDLE
        self._family_manager: Optional[FamilyManager] = None
        
        # Configure grid - main layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)  # Content area expands
        
        # Create UI sections
        self._create_header()
        self._create_content()
        self._create_progress_section()
        
        # Initial state
        self._update_control_states()

    def _create_header(self) -> None:
        """Create section header."""
        header_frame = create_frame(self, variant="default")
        header_frame.grid(row=0, column=0, sticky="ew", padx=SPACING["md"], pady=SPACING["sm"])
        
        title_label = create_label(
            header_frame,
            variant="heading_small",
            text="📧 成员管理"
        )
        title_label.pack(side="left")

    def _create_content(self) -> None:
        """Create main content area with email input and controls."""
        content_frame = create_frame(self, variant="default")
        content_frame.grid(row=1, column=0, sticky="nsew", padx=SPACING["md"], pady=(0, SPACING["sm"]))
        content_frame.grid_columnconfigure(0, weight=1)
        content_frame.grid_columnconfigure(1, weight=0)
        content_frame.grid_rowconfigure(0, weight=1)
        
        # Left side - Email input area
        self._create_email_input_area(content_frame)
        
        # Right side - Controls
        self._create_controls_area(content_frame)

    def _create_email_input_area(self, parent) -> None:
        """Create email input area with text box and action buttons."""
        left_frame = create_frame(parent, variant="default")
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, SPACING["md"]))
        left_frame.grid_columnconfigure(0, weight=1)
        left_frame.grid_rowconfigure(1, weight=1)
        
        # Email list label
        list_label = create_label(
            left_frame,
            variant="default",
            text="待添加邮箱列表:"
        )
        list_label.grid(row=0, column=0, sticky="w", pady=(0, SPACING["xs"]))
        
        # Email text area
        self.email_textbox = create_textbox(left_frame, height=150)
        self.email_textbox.grid(row=1, column=0, sticky="nsew", pady=(0, SPACING["xs"]))
        self.email_textbox.insert("0.0", "# 每行一个邮箱地址\n# 例如:\n# user1@gmail.com\n# user2@gmail.com")
        
        # Button row
        button_frame = create_frame(left_frame, variant="default")
        button_frame.grid(row=2, column=0, sticky="ew")
        
        self.clear_button = create_button(
            button_frame,
            variant="text",
            text="清空",
            command=self._on_clear_click,
            width=60
        )
        self.clear_button.pack(side="left", padx=(0, SPACING["xs"]))
        
        self.import_button = create_button(
            button_frame,
            variant="secondary",
            text="从文件导入",
            command=self._on_import_click,
            width=100
        )
        self.import_button.pack(side="left")
        
        # Count and validation label
        self.count_label = create_label(
            button_frame,
            variant="secondary",
            text=""
        )
        self.count_label.pack(side="left", padx=SPACING["sm"])
        
        # Bind text change to update count
        self.email_textbox.bind("<KeyRelease>", lambda e: self._update_count())

    def _create_controls_area(self, parent) -> None:
        """Create operation controls area with buttons and options."""
        right_frame = create_frame(parent, variant="default")
        right_frame.grid(row=0, column=1, sticky="ns")
        
        # Start button
        self.start_button = create_button(
            right_frame,
            variant="primary",
            text="▶ 开始添加",
            command=self._on_start_click,
            width=120,
            height=40
        )
        self.start_button.pack(pady=(0, SPACING["sm"]))
        
        # Stop button
        self.stop_button = create_button(
            right_frame,
            variant="danger",
            text="⏹ 停止",
            command=self._on_stop_click,
            width=120,
            height=40
        )
        self.stop_button.pack(pady=(0, SPACING["md"]))
        
        # Options separator
        options_label = create_label(
            right_frame,
            variant="secondary",
            text="选项"
        )
        options_label.pack(pady=(SPACING["sm"], SPACING["xs"]))
        
        # Headless switch
        self.headless_var = ctk.BooleanVar(value=self.config.browser.headless)
        self.headless_switch = ctk.CTkSwitch(
            right_frame,
            text="无头模式",
            variable=self.headless_var,
            **get_switch_style()
        )
        self.headless_switch.pack(pady=SPACING["xs"], anchor="w")
        
        # Delay settings
        self._create_delay_settings(right_frame)

    def _create_delay_settings(self, parent) -> None:
        """Create delay settings controls."""
        theme = get_theme_config()
        
        delay_frame = create_frame(parent, variant="default")
        delay_frame.pack(pady=SPACING["xs"], anchor="w")
        
        delay_label = create_label(
            delay_frame,
            variant="secondary",
            text="延迟:"
        )
        delay_label.pack(side="left")
        
        self.min_delay_entry = create_entry(delay_frame, width=40, placeholder_text="2")
        self.min_delay_entry.pack(side="left", padx=2)
        self.min_delay_entry.insert(0, str(self.config.operation.min_delay))
        
        dash_label = create_label(delay_frame, variant="secondary", text="-")
        dash_label.pack(side="left")
        
        self.max_delay_entry = create_entry(delay_frame, width=40, placeholder_text="5")
        self.max_delay_entry.pack(side="left", padx=2)
        self.max_delay_entry.insert(0, str(self.config.operation.max_delay))
        
        sec_label = create_label(delay_frame, variant="secondary", text="秒")
        sec_label.pack(side="left")

    def _create_progress_section(self) -> None:
        """Create progress display section."""
        progress_frame = create_frame(self, variant="default")
        progress_frame.grid(row=2, column=0, sticky="ew", padx=SPACING["md"], pady=(0, SPACING["md"]))
        progress_frame.grid_columnconfigure(0, weight=1)
        
        # Progress display component
        self.progress_display = ProgressDisplay(
            progress_frame,
            show_percentage=True,
            show_counts=True
        )
        self.progress_display.grid(row=0, column=0, sticky="ew")
        self.progress_display.grid_remove()  # Hidden by default

    # ===== State Management =====

    def _update_control_states(self) -> None:
        """
        Update control button states based on current operation state.
        
        Requirements: 3.3 - Operation controls with appropriate visual states
        """
        has_valid_emails = self._has_valid_emails()
        
        if self._state == OperationState.IDLE:
            # Start enabled only when idle with valid emails
            self.start_button.configure(state="normal" if has_valid_emails else "disabled")
            self.stop_button.configure(state="disabled")
            self.email_textbox.configure(state="normal")
            self.import_button.configure(state="normal")
            self.clear_button.configure(state="normal")
            self.headless_switch.configure(state="normal")
            self.min_delay_entry.configure(state="normal")
            self.max_delay_entry.configure(state="normal")
            
        elif self._state == OperationState.RUNNING:
            # Stop enabled only when running
            self.start_button.configure(state="disabled")
            self.stop_button.configure(state="normal")
            self.email_textbox.configure(state="disabled")
            self.import_button.configure(state="disabled")
            self.clear_button.configure(state="disabled")
            self.headless_switch.configure(state="disabled")
            self.min_delay_entry.configure(state="disabled")
            self.max_delay_entry.configure(state="disabled")
            
        elif self._state == OperationState.COMPLETED:
            # Same as idle
            self.start_button.configure(state="normal" if has_valid_emails else "disabled")
            self.stop_button.configure(state="disabled")
            self.email_textbox.configure(state="normal")
            self.import_button.configure(state="normal")
            self.clear_button.configure(state="normal")
            self.headless_switch.configure(state="normal")
            self.min_delay_entry.configure(state="normal")
            self.max_delay_entry.configure(state="normal")

    def _has_valid_emails(self) -> bool:
        """Check if there are valid emails in the input."""
        text = self.email_textbox.get("0.0", "end")
        valid_emails, _ = parse_emails_validated(text)
        return len(valid_emails) > 0

    # ===== Event Handlers =====

    def _on_clear_click(self) -> None:
        """Handle clear button click."""
        self.email_textbox.delete("0.0", "end")
        self._members = []
        self._update_count()
        self._update_control_states()

    def _on_import_click(self) -> None:
        """Handle import button click."""
        file_path = filedialog.askopenfilename(
            title="选择邮箱列表文件",
            filetypes=[
                ("文本文件", "*.txt"),
                ("CSV 文件", "*.csv"),
                ("所有文件", "*.*")
            ]
        )
        
        if file_path:
            try:
                members = load_emails_from_file(file_path)
                # Append to existing text
                current_text = self.email_textbox.get("0.0", "end").strip()
                if current_text and not current_text.startswith("#"):
                    new_emails = "\n".join(m.email for m in members)
                    self.email_textbox.insert("end", f"\n{new_emails}")
                else:
                    self.email_textbox.delete("0.0", "end")
                    self.email_textbox.insert("0.0", "\n".join(m.email for m in members))
                
                self._update_count()
                self._update_control_states()
                logger.info(f"Imported {len(members)} emails from {file_path}")
                
            except Exception as e:
                logger.error(f"Import failed: {e}")

    def _on_start_click(self) -> None:
        """Handle start button click."""
        # Parse email list
        text = self.email_textbox.get("0.0", "end")
        self._members = parse_email_list(text)
        
        # Filter out comments and invalid
        valid_members = [m for m in self._members if not m.email.startswith("#")]
        
        if not valid_members:
            logger.warning("No valid emails to process")
            return
        
        self._members = valid_members
        self._update_count()
        
        # Update state
        self._state = OperationState.RUNNING
        self._update_control_states()
        
        # Show and initialize progress
        self.progress_display.grid()
        self.progress_display.set_indeterminate()
        
        # Notify parent
        if self._on_start:
            self._on_start()
        
        # Start operation in background
        self._start_batch_operation()

    def _on_stop_click(self) -> None:
        """Handle stop button click."""
        if self._family_manager:
            self._family_manager.stop()
        
        self._on_operation_complete(None)

    def _start_batch_operation(self) -> None:
        """Start batch invite operation in background thread."""
        def run_operation():
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                try:
                    browser_manager = get_browser_manager()
                    self._family_manager = FamilyManager(browser_manager, self.config)
                    
                    # Set callbacks
                    self._family_manager.set_callbacks(
                        on_progress=lambda c, t: self.after(0, lambda: self._on_progress(c, t)),
                        on_member_result=lambda m, r: self.after(0, lambda: self._on_member_result(m, r)),
                        on_error=lambda e: self.after(0, lambda: self._on_error(e))
                    )
                    
                    # Run batch operation
                    result = loop.run_until_complete(
                        self._family_manager.invite_members_batch(self._members)
                    )
                    
                    self.after(0, lambda: self._on_operation_complete(result))
                    
                finally:
                    loop.close()
                    
            except Exception as e:
                logger.error(f"Operation error: {e}")
                self.after(0, lambda: self._on_operation_complete(None))
        
        thread = threading.Thread(target=run_operation, daemon=True)
        thread.start()

    def _on_progress(self, current: int, total: int) -> None:
        """Handle progress update."""
        # Update progress display
        self.progress_display.update_progress(current, total)
        
        # Also notify parent if it has update_progress method
        parent = self.master
        if hasattr(parent, 'update_progress'):
            parent.update_progress(current, total)

    def _on_member_result(self, member: Member, result: OperationResult) -> None:
        """Handle individual member result."""
        self._update_count()

    def _on_error(self, error) -> None:
        """Handle operation error."""
        logger.error(f"Operation error: {error}")

    def _on_operation_complete(self, result: Optional[BatchOperationResult]) -> None:
        """Handle operation completion."""
        self._state = OperationState.COMPLETED
        self._update_control_states()
        
        # Update progress display to show completion
        if result:
            self.progress_display.set_completed(
                success=result.success_count > 0,
                message=result.get_summary_text() if hasattr(result, 'get_summary_text') else None
            )
        else:
            self.progress_display.set_completed(success=False, message="操作已停止")
        
        # Reset progress on parent
        parent = self.master
        if hasattr(parent, 'reset_progress'):
            parent.reset_progress()
        
        # Notify parent
        if self._on_stop:
            self._on_stop()
        
        if result:
            logger.info(f"Batch operation complete: {result.get_summary_text()}")

    def _update_count(self) -> None:
        """Update email count label."""
        text = self.email_textbox.get("0.0", "end")
        valid_emails, invalid_emails = parse_emails_validated(text)
        
        completed = sum(1 for m in self._members if m.is_completed)
        total = len(valid_emails) if self._state == OperationState.IDLE else len(self._members)
        
        if self._state == OperationState.RUNNING and self._members:
            self.count_label.configure(text=f"进度: {completed}/{total}")
        else:
            if invalid_emails:
                self.count_label.configure(text=f"共 {total} 个有效邮箱, {len(invalid_emails)} 个无效")
            else:
                self.count_label.configure(text=f"共 {total} 个邮箱")

    # ===== Public Methods =====

    def set_enabled(self, enabled: bool) -> None:
        """
        Enable/disable the panel.
        
        Args:
            enabled: Whether to enable the panel
        """
        if not enabled:
            self.email_textbox.configure(state="disabled")
            self.start_button.configure(state="disabled")
            self.stop_button.configure(state="disabled")
            self.import_button.configure(state="disabled")
            self.clear_button.configure(state="disabled")
            self.headless_switch.configure(state="disabled")
            self.min_delay_entry.configure(state="disabled")
            self.max_delay_entry.configure(state="disabled")
        else:
            self._update_control_states()

    def get_email_list(self) -> List[str]:
        """
        Get list of valid email addresses.
        
        Returns:
            List of valid email strings
        """
        text = self.email_textbox.get("0.0", "end")
        valid_emails, _ = parse_emails_validated(text)
        return valid_emails

    def validate_emails(self) -> Tuple[List[str], List[str]]:
        """
        Validate emails in the input.
        
        Returns:
            Tuple of (valid_emails, invalid_emails)
        """
        text = self.email_textbox.get("0.0", "end")
        return parse_emails_validated(text)

    def update_progress(self, current: int, total: int) -> None:
        """
        Update progress display.
        
        Args:
            current: Current item number
            total: Total items
        """
        self.progress_display.update_progress(current, total)

    def reset(self) -> None:
        """Reset the panel to initial state."""
        self._state = OperationState.IDLE
        self._members = []
        self.progress_display.reset()
        self.progress_display.grid_remove()
        self._update_control_states()
        self._update_count()

    def stop_operation(self) -> None:
        """Stop running operation."""
        if self._state == OperationState.RUNNING and self._family_manager:
            self._family_manager.stop()

    def get_members(self) -> List[Member]:
        """Get current member list."""
        return self._members

    def is_running(self) -> bool:
        """Check if operation is currently running."""
        return self._state == OperationState.RUNNING
