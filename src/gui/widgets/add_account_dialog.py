"""
Add Account Dialog Module
Dialog for adding new account credentials
"""

import customtkinter as ctk
from typing import Optional, Callable

from ..theme import (
    COLORS, FONTS, SPACING,
    get_frame_style, get_button_style, get_label_style, get_entry_style
)


class AddAccountDialog(ctk.CTkToplevel):
    """
    Dialog for adding new account credentials

    Features:
    - Email, password, TOTP secret inputs
    - Option to save credentials
    - Option to login immediately
    """

    def __init__(
        self,
        parent,
        on_submit: Optional[Callable[[str, str, Optional[str], bool], None]] = None,
        on_cancel: Optional[Callable[[], None]] = None,
        prefill_email: Optional[str] = None
    ):
        """
        Initialize add account dialog

        Args:
            parent: Parent window
            on_submit: Callback when submitted (email, password, totp_secret, login_now)
            on_cancel: Callback when cancelled
            prefill_email: Optional email to prefill
        """
        super().__init__(parent)

        self._on_submit = on_submit
        self._on_cancel = on_cancel

        # Window configuration
        self.title("添加账号")
        self.geometry("450x350")
        self.resizable(False, False)

        # Center on parent
        self.transient(parent)
        self.grab_set()

        # Configure grid
        self.grid_columnconfigure(0, weight=1)

        # Main frame
        main_frame = ctk.CTkFrame(self, **get_frame_style("default"))
        main_frame.grid(row=0, column=0, sticky="nsew", padx=SPACING["lg"], pady=SPACING["lg"])
        main_frame.grid_columnconfigure(1, weight=1)

        row = 0

        # Title
        title_label = ctk.CTkLabel(
            main_frame,
            text="添加账号",
            font=FONTS["heading_small"],
            text_color=COLORS["text_primary"]
        )
        title_label.grid(row=row, column=0, columnspan=2, sticky="w", pady=(0, SPACING["md"]))
        row += 1

        # Email input
        email_label = ctk.CTkLabel(
            main_frame,
            text="Google 邮箱:",
            **get_label_style("default")
        )
        email_label.grid(row=row, column=0, sticky="w", pady=SPACING["xs"])

        self.email_entry = ctk.CTkEntry(
            main_frame,
            placeholder_text="example@gmail.com",
            width=280,
            **get_entry_style()
        )
        self.email_entry.grid(row=row, column=1, sticky="ew", pady=SPACING["xs"])

        if prefill_email:
            self.email_entry.insert(0, prefill_email)
        row += 1

        # Password input
        password_label = ctk.CTkLabel(
            main_frame,
            text="密码:",
            **get_label_style("default")
        )
        password_label.grid(row=row, column=0, sticky="w", pady=SPACING["xs"])

        self.password_entry = ctk.CTkEntry(
            main_frame,
            placeholder_text="输入密码",
            width=280,
            show="●",
            **get_entry_style()
        )
        self.password_entry.grid(row=row, column=1, sticky="ew", pady=SPACING["xs"])
        row += 1

        # TOTP secret input
        totp_label = ctk.CTkLabel(
            main_frame,
            text="2FA 密钥:",
            **get_label_style("default")
        )
        totp_label.grid(row=row, column=0, sticky="w", pady=SPACING["xs"])

        totp_frame = ctk.CTkFrame(main_frame, **get_frame_style("default"))
        totp_frame.grid(row=row, column=1, sticky="ew", pady=SPACING["xs"])
        totp_frame.grid_columnconfigure(0, weight=1)

        self.totp_entry = ctk.CTkEntry(
            totp_frame,
            placeholder_text="可选 (如: JBSWY3DPEHPK3PXP)",
            width=250,
            show="●",
            **get_entry_style()
        )
        self.totp_entry.grid(row=0, column=0, sticky="ew")

        # Toggle visibility button
        self.totp_visible = False
        self.totp_toggle_btn = ctk.CTkButton(
            totp_frame,
            text="👁",
            width=30,
            command=self._toggle_totp_visibility,
            **get_button_style("secondary")
        )
        self.totp_toggle_btn.grid(row=0, column=1, padx=(SPACING["xs"], 0))
        row += 1

        # Help text
        help_text = ctk.CTkLabel(
            main_frame,
            text="💡 2FA 密钥是设置身份验证器时显示的 Base32 密钥",
            font=FONTS["body_small"],
            text_color=COLORS["text_secondary"]
        )
        help_text.grid(row=row, column=0, columnspan=2, sticky="w", pady=(0, SPACING["sm"]))
        row += 1

        # Options frame
        options_frame = ctk.CTkFrame(main_frame, **get_frame_style("default"))
        options_frame.grid(row=row, column=0, columnspan=2, sticky="w", pady=SPACING["sm"])

        self.login_now_var = ctk.BooleanVar(value=False)
        login_now_check = ctk.CTkCheckBox(
            options_frame,
            text="立即登录",
            variable=self.login_now_var,
            font=FONTS["body_small"],
            text_color=COLORS["text_secondary"]
        )
        login_now_check.grid(row=0, column=0, padx=(0, SPACING["md"]))
        row += 1

        # Error message
        self.error_label = ctk.CTkLabel(
            main_frame,
            text="",
            font=FONTS["body_small"],
            text_color=COLORS["error"]
        )
        self.error_label.grid(row=row, column=0, columnspan=2, sticky="w", pady=SPACING["xs"])
        row += 1

        # Button frame
        button_frame = ctk.CTkFrame(main_frame, **get_frame_style("default"))
        button_frame.grid(row=row, column=0, columnspan=2, sticky="e", pady=(SPACING["sm"], 0))

        # Cancel button
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="取消",
            command=self._on_cancel_click,
            width=80,
            **get_button_style("secondary")
        )
        cancel_btn.grid(row=0, column=0, padx=(0, SPACING["sm"]))

        # Add button
        add_btn = ctk.CTkButton(
            button_frame,
            text="添加",
            command=self._on_add_click,
            width=80,
            **get_button_style("primary")
        )
        add_btn.grid(row=0, column=1)

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_cancel_click)

        # Focus on email entry
        self.email_entry.focus_set()

    def _toggle_totp_visibility(self) -> None:
        """Toggle TOTP secret visibility"""
        self.totp_visible = not self.totp_visible
        if self.totp_visible:
            self.totp_entry.configure(show="")
            self.totp_toggle_btn.configure(text="🔒")
        else:
            self.totp_entry.configure(show="●")
            self.totp_toggle_btn.configure(text="👁")

    def _on_add_click(self) -> None:
        """Handle add button click"""
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        totp_secret = self.totp_entry.get().strip() or None

        # Validation
        if not email:
            self.error_label.configure(text="请输入邮箱地址")
            return

        if "@" not in email:
            self.error_label.configure(text="请输入有效的邮箱地址")
            return

        if not password:
            self.error_label.configure(text="请输入密码")
            return

        # Submit
        if self._on_submit:
            self._on_submit(email, password, totp_secret, self.login_now_var.get())
        self.destroy()

    def _on_cancel_click(self) -> None:
        """Handle cancel button click"""
        if self._on_cancel:
            self._on_cancel()
        self.destroy()
