"""
Confirm Dialog Module
Generic confirmation dialog component
"""

import customtkinter as ctk
from typing import Optional, Callable

from ..theme import (
    COLORS, FONTS, SPACING,
    get_frame_style, get_button_style, get_label_style
)


class ConfirmDialog(ctk.CTkToplevel):
    """
    Generic confirmation dialog

    Features:
    - Customizable title, message, and buttons
    - Optional checkbox for additional options
    - Modal behavior
    """

    def __init__(
        self,
        parent,
        title: str = "确认",
        message: str = "确定要执行此操作吗？",
        confirm_text: str = "确认",
        cancel_text: str = "取消",
        confirm_style: str = "primary",
        checkbox_text: Optional[str] = None,
        checkbox_default: bool = True,
        on_confirm: Optional[Callable[[bool], None]] = None,
        on_cancel: Optional[Callable[[], None]] = None
    ):
        """
        Initialize confirmation dialog

        Args:
            parent: Parent window
            title: Dialog title
            message: Message to display
            confirm_text: Confirm button text
            cancel_text: Cancel button text
            confirm_style: Confirm button style (primary, danger, success)
            checkbox_text: Optional checkbox label
            checkbox_default: Default checkbox state
            on_confirm: Callback when confirmed (receives checkbox state)
            on_cancel: Callback when cancelled
        """
        super().__init__(parent)

        self._on_confirm = on_confirm
        self._on_cancel = on_cancel
        self._result: Optional[bool] = None

        # Window configuration
        self.title(title)
        self.geometry("400x200")
        self.resizable(False, False)

        # Center on parent
        self.transient(parent)
        self.grab_set()

        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Main frame
        main_frame = ctk.CTkFrame(self, **get_frame_style("default"))
        main_frame.grid(row=0, column=0, sticky="nsew", padx=SPACING["lg"], pady=SPACING["lg"])
        main_frame.grid_columnconfigure(0, weight=1)

        # Title
        title_label = ctk.CTkLabel(
            main_frame,
            text=title,
            font=FONTS["heading_small"],
            text_color=COLORS["text_primary"]
        )
        title_label.grid(row=0, column=0, sticky="w", pady=(0, SPACING["md"]))

        # Message
        message_label = ctk.CTkLabel(
            main_frame,
            text=message,
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            wraplength=350,
            justify="left"
        )
        message_label.grid(row=1, column=0, sticky="w", pady=(0, SPACING["md"]))

        # Checkbox (optional)
        self.checkbox_var = ctk.BooleanVar(value=checkbox_default)
        if checkbox_text:
            checkbox = ctk.CTkCheckBox(
                main_frame,
                text=checkbox_text,
                variable=self.checkbox_var,
                font=FONTS["body_small"],
                text_color=COLORS["text_secondary"]
            )
            checkbox.grid(row=2, column=0, sticky="w", pady=(0, SPACING["md"]))

        # Button frame
        button_frame = ctk.CTkFrame(main_frame, **get_frame_style("default"))
        button_frame.grid(row=3, column=0, sticky="e", pady=(SPACING["sm"], 0))

        # Cancel button
        cancel_btn = ctk.CTkButton(
            button_frame,
            text=cancel_text,
            command=self._on_cancel_click,
            width=80,
            **get_button_style("secondary")
        )
        cancel_btn.grid(row=0, column=0, padx=(0, SPACING["sm"]))

        # Confirm button
        confirm_btn = ctk.CTkButton(
            button_frame,
            text=confirm_text,
            command=self._on_confirm_click,
            width=80,
            **get_button_style(confirm_style)
        )
        confirm_btn.grid(row=0, column=1)

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_cancel_click)

        # Focus on cancel button (safer default)
        cancel_btn.focus_set()

    def _on_confirm_click(self) -> None:
        """Handle confirm button click"""
        self._result = True
        if self._on_confirm:
            self._on_confirm(self.checkbox_var.get())
        self.destroy()

    def _on_cancel_click(self) -> None:
        """Handle cancel button click"""
        self._result = False
        if self._on_cancel:
            self._on_cancel()
        self.destroy()

    def get_result(self) -> Optional[bool]:
        """Get dialog result (True=confirmed, False=cancelled, None=still open)"""
        return self._result


class DeleteAccountDialog(ConfirmDialog):
    """
    Specialized dialog for deleting accounts

    Shows account email and option to delete session data
    """

    def __init__(
        self,
        parent,
        email: str,
        on_confirm: Optional[Callable[[bool], None]] = None,
        on_cancel: Optional[Callable[[], None]] = None
    ):
        """
        Initialize delete account dialog

        Args:
            parent: Parent window
            email: Account email to delete
            on_confirm: Callback when confirmed (receives delete_session flag)
            on_cancel: Callback when cancelled
        """
        super().__init__(
            parent=parent,
            title="删除账号",
            message=f"确定要删除账号 {email} 吗？\n\n此操作将删除保存的登录凭据。",
            confirm_text="删除",
            cancel_text="取消",
            confirm_style="danger",
            checkbox_text="同时删除保存的会话数据",
            checkbox_default=False,  # Default to preserve session as per user preference
            on_confirm=on_confirm,
            on_cancel=on_cancel
        )


class SwitchConfirmDialog(ConfirmDialog):
    """
    Specialized dialog for confirming account switch during operation
    """

    def __init__(
        self,
        parent,
        email: str,
        on_confirm: Optional[Callable[[bool], None]] = None,
        on_cancel: Optional[Callable[[], None]] = None
    ):
        """
        Initialize switch confirm dialog

        Args:
            parent: Parent window
            email: Target account email
            on_confirm: Callback when confirmed
            on_cancel: Callback when cancelled
        """
        super().__init__(
            parent=parent,
            title="切换账号",
            message=f"当前有操作正在进行中。\n\n确定要切换到 {email} 吗？\n当前操作将被中断。",
            confirm_text="切换",
            cancel_text="取消",
            confirm_style="primary",
            checkbox_text=None,
            on_confirm=on_confirm,
            on_cancel=on_cancel
        )
