"""
Member Frame Module
Email list management and batch operation controls
"""

import customtkinter as ctk
from typing import Optional, Callable, List
from tkinter import filedialog
import asyncio
import threading

from ..theme import (
    COLORS, FONTS, SPACING,
    get_frame_style, get_button_style, get_label_style, get_textbox_style, get_switch_style
)
from ..widgets.email_list import EmailListWidget
from ...automation.browser import get_browser_manager
from ...automation.family_manager import FamilyManager
from ...models.member import Member, parse_email_list, load_emails_from_file
from ...models.result import OperationResult, BatchOperationResult
from ...utils.config import Config
from ...utils.logger import get_logger

logger = get_logger(__name__)


class MemberFrame(ctk.CTkFrame):
    """
    Member management frame

    Features:
    - Email list input (text area or file import)
    - Operation controls (start/stop)
    - Options (headless mode, delay settings)
    """

    def __init__(
        self,
        parent,
        config: Optional[Config] = None,
        on_start: Optional[Callable[[], None]] = None,
        on_stop: Optional[Callable[[], None]] = None
    ):
        """
        Initialize member frame

        Args:
            parent: Parent widget
            config: Application configuration
            on_start: Callback when operation starts
            on_stop: Callback when operation stops
        """
        super().__init__(parent, **get_frame_style("card"))

        self.config = config or Config.get_instance()
        self._on_start = on_start
        self._on_stop = on_stop

        # State
        self._members: List[Member] = []
        self._is_running = False
        self._family_manager: Optional[FamilyManager] = None

        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)

        # Create UI
        self._create_header()
        self._create_content()

    def _create_header(self) -> None:
        """Create section header"""
        header_frame = ctk.CTkFrame(self, **get_frame_style("default"))
        header_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=SPACING["md"], pady=SPACING["sm"])

        title_label = ctk.CTkLabel(
            header_frame,
            text="📧 成员管理",
            font=FONTS["heading_small"],
            text_color=COLORS["text_primary"]
        )
        title_label.grid(row=0, column=0, sticky="w")

    def _create_content(self) -> None:
        """Create main content area"""
        # Left side - Email list
        left_frame = ctk.CTkFrame(self, **get_frame_style("default"))
        left_frame.grid(row=1, column=0, sticky="nsew", padx=SPACING["md"], pady=(0, SPACING["md"]))
        left_frame.grid_columnconfigure(0, weight=1)
        left_frame.grid_rowconfigure(1, weight=1)

        # Email list label
        list_label = ctk.CTkLabel(
            left_frame,
            text="待添加邮箱列表:",
            **get_label_style("default")
        )
        list_label.grid(row=0, column=0, sticky="w", pady=(0, SPACING["xs"]))

        # Email text area
        self.email_textbox = ctk.CTkTextbox(
            left_frame,
            height=150,
            **get_textbox_style()
        )
        self.email_textbox.grid(row=1, column=0, sticky="nsew", pady=(0, SPACING["xs"]))
        self.email_textbox.insert("0.0", "# 每行一个邮箱地址\n# 例如:\n# user1@gmail.com\n# user2@gmail.com")

        # Button row
        button_frame = ctk.CTkFrame(left_frame, **get_frame_style("default"))
        button_frame.grid(row=2, column=0, sticky="ew")

        self.clear_button = ctk.CTkButton(
            button_frame,
            text="清空",
            command=self._on_clear_click,
            width=60,
            **get_button_style("text")
        )
        self.clear_button.grid(row=0, column=0, padx=(0, SPACING["xs"]))

        self.import_button = ctk.CTkButton(
            button_frame,
            text="从文件导入",
            command=self._on_import_click,
            width=100,
            **get_button_style("secondary")
        )
        self.import_button.grid(row=0, column=1)

        # Count label
        self.count_label = ctk.CTkLabel(
            button_frame,
            text="",
            font=FONTS["body_small"],
            text_color=COLORS["text_secondary"]
        )
        self.count_label.grid(row=0, column=2, padx=SPACING["sm"])

        # Right side - Controls
        right_frame = ctk.CTkFrame(self, **get_frame_style("default"))
        right_frame.grid(row=1, column=1, sticky="ns", padx=(0, SPACING["md"]), pady=(0, SPACING["md"]))

        # Start/Stop buttons
        self.start_button = ctk.CTkButton(
            right_frame,
            text="▶ 开始添加",
            command=self._on_start_click,
            width=120,
            height=40,
            **get_button_style("primary")
        )
        self.start_button.grid(row=0, column=0, pady=(0, SPACING["sm"]))

        self.stop_button = ctk.CTkButton(
            right_frame,
            text="⏹ 停止",
            command=self._on_stop_click,
            width=120,
            height=40,
            **get_button_style("danger")
        )
        self.stop_button.grid(row=1, column=0, pady=(0, SPACING["md"]))
        self.stop_button.configure(state="disabled")

        # Options separator
        options_label = ctk.CTkLabel(
            right_frame,
            text="选项",
            font=FONTS["body_small"],
            text_color=COLORS["text_secondary"]
        )
        options_label.grid(row=2, column=0, pady=(SPACING["sm"], SPACING["xs"]))

        # Headless switch
        self.headless_var = ctk.BooleanVar(value=self.config.browser.headless)
        self.headless_switch = ctk.CTkSwitch(
            right_frame,
            text="无头模式",
            variable=self.headless_var,
            **get_switch_style()
        )
        self.headless_switch.grid(row=3, column=0, pady=SPACING["xs"], sticky="w")

        # Delay settings
        delay_frame = ctk.CTkFrame(right_frame, **get_frame_style("default"))
        delay_frame.grid(row=4, column=0, pady=SPACING["xs"], sticky="w")

        delay_label = ctk.CTkLabel(
            delay_frame,
            text="延迟:",
            font=FONTS["body_small"]
        )
        delay_label.grid(row=0, column=0)

        self.min_delay_entry = ctk.CTkEntry(
            delay_frame,
            width=40,
            placeholder_text="2"
        )
        self.min_delay_entry.grid(row=0, column=1, padx=2)
        self.min_delay_entry.insert(0, str(self.config.operation.min_delay))

        dash_label = ctk.CTkLabel(delay_frame, text="-", font=FONTS["body_small"])
        dash_label.grid(row=0, column=2)

        self.max_delay_entry = ctk.CTkEntry(
            delay_frame,
            width=40,
            placeholder_text="5"
        )
        self.max_delay_entry.grid(row=0, column=3, padx=2)
        self.max_delay_entry.insert(0, str(self.config.operation.max_delay))

        sec_label = ctk.CTkLabel(delay_frame, text="秒", font=FONTS["body_small"])
        sec_label.grid(row=0, column=4)

        # Bind text change to update count
        self.email_textbox.bind("<KeyRelease>", lambda e: self._update_count())

    # ===== Event Handlers =====

    def _on_clear_click(self) -> None:
        """Handle clear button click"""
        self.email_textbox.delete("0.0", "end")
        self._members = []
        self._update_count()

    def _on_import_click(self) -> None:
        """Handle import button click"""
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
                logger.info(f"Imported {len(members)} emails from {file_path}")

            except Exception as e:
                logger.error(f"Import failed: {e}")

    def _on_start_click(self) -> None:
        """Handle start button click"""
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

        # Update UI state
        self._is_running = True
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.email_textbox.configure(state="disabled")
        self.import_button.configure(state="disabled")
        self.clear_button.configure(state="disabled")

        # Notify parent
        if self._on_start:
            self._on_start()

        # Start operation in background
        self._start_batch_operation()

    def _on_stop_click(self) -> None:
        """Handle stop button click"""
        if self._family_manager:
            self._family_manager.stop()

        self._on_operation_complete(None)

    def _start_batch_operation(self) -> None:
        """Start batch invite operation"""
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
        """Handle progress update"""
        # Find main window and update progress
        parent = self.master
        if hasattr(parent, 'update_progress'):
            parent.update_progress(current, total)

    def _on_member_result(self, member: Member, result: OperationResult) -> None:
        """Handle member result"""
        # Update count
        self._update_count()

    def _on_error(self, error) -> None:
        """Handle error"""
        logger.error(f"Operation error: {error}")

    def _on_operation_complete(self, result: Optional[BatchOperationResult]) -> None:
        """Handle operation completion"""
        self._is_running = False

        # Update UI state
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        self.email_textbox.configure(state="normal")
        self.import_button.configure(state="normal")
        self.clear_button.configure(state="normal")

        # Reset progress
        parent = self.master
        if hasattr(parent, 'reset_progress'):
            parent.reset_progress()

        # Notify parent
        if self._on_stop:
            self._on_stop()

        if result:
            logger.info(f"Batch operation complete: {result.get_summary_text()}")

    def _update_count(self) -> None:
        """Update email count label"""
        text = self.email_textbox.get("0.0", "end")
        members = parse_email_list(text)
        valid = [m for m in members if not m.email.startswith("#")]

        completed = sum(1 for m in self._members if m.is_completed)
        total = len(valid) if not self._is_running else len(self._members)

        if self._is_running and self._members:
            self.count_label.configure(text=f"进度: {completed}/{total}")
        else:
            self.count_label.configure(text=f"共 {total} 个邮箱")

    # ===== Public Methods =====

    def set_enabled(self, enabled: bool) -> None:
        """Enable/disable the frame"""
        state = "normal" if enabled else "disabled"

        self.email_textbox.configure(state=state)
        self.start_button.configure(state=state if enabled and not self._is_running else "disabled")
        self.import_button.configure(state=state)
        self.clear_button.configure(state=state)

    def stop_operation(self) -> None:
        """Stop running operation"""
        if self._is_running and self._family_manager:
            self._family_manager.stop()

    def get_members(self) -> List[Member]:
        """Get current member list"""
        return self._members
