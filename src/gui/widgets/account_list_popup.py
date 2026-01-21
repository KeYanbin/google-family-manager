"""
Account List Popup Module
Popup window for managing saved accounts
"""

import customtkinter as ctk
from typing import Optional, Callable, List

from ..theme import (
    COLORS, FONTS, SPACING,
    get_frame_style, get_button_style, get_label_style
)
from ...models.account import Account, AccountStatus


class AccountItemWidget(ctk.CTkFrame):
    """
    Single account item in the list

    Displays account info with status and action buttons
    """

    def __init__(
        self,
        parent,
        account: Account,
        is_current: bool = False,
        on_select: Optional[Callable[[str], None]] = None,
        on_delete: Optional[Callable[[str], None]] = None
    ):
        """
        Initialize account item

        Args:
            parent: Parent widget
            account: Account data
            is_current: Whether this is the current account
            on_select: Callback when account is selected
            on_delete: Callback when delete is clicked
        """
        # Use different background for current account
        bg_color = COLORS["primary_light"] if is_current else COLORS["surface"]
        super().__init__(parent, fg_color=bg_color, corner_radius=8)

        self._account = account
        self._on_select = on_select
        self._on_delete = on_delete

        self.grid_columnconfigure(1, weight=1)

        # Status indicator
        status_label = ctk.CTkLabel(
            self,
            text=account.status_icon,
            font=("Segoe UI", 16),
            text_color=account.status_color,
            width=24
        )
        status_label.grid(row=0, column=0, rowspan=2, padx=SPACING["sm"], pady=SPACING["sm"])

        # Email and status info
        info_frame = ctk.CTkFrame(self, fg_color="transparent")
        info_frame.grid(row=0, column=1, rowspan=2, sticky="nsew", pady=SPACING["sm"])
        info_frame.grid_columnconfigure(0, weight=1)

        # Email (clickable)
        email_label = ctk.CTkLabel(
            info_frame,
            text=account.email,
            font=FONTS["body"],
            text_color=COLORS["text_primary"],
            cursor="hand2" if on_select else None
        )
        email_label.grid(row=0, column=0, sticky="w")
        if on_select:
            email_label.bind("<Button-1>", lambda e: on_select(account.email))

        # Status text and last used
        status_parts = [account.status_text]
        last_used = account.format_last_used()
        if last_used != "从未使用":
            status_parts.append(f"上次使用: {last_used}")

        status_text = " · ".join(status_parts)
        status_label2 = ctk.CTkLabel(
            info_frame,
            text=status_text,
            font=FONTS["body_small"],
            text_color=COLORS["text_secondary"]
        )
        status_label2.grid(row=1, column=0, sticky="w")

        # Current account indicator
        if is_current:
            current_label = ctk.CTkLabel(
                self,
                text="当前",
                font=FONTS["body_small"],
                text_color=COLORS["primary"],
                fg_color=COLORS["surface"],
                corner_radius=4,
                padx=6,
                pady=2
            )
            current_label.grid(row=0, column=2, padx=SPACING["sm"])

        # Delete button
        if on_delete:
            delete_btn = ctk.CTkButton(
                self,
                text="删除",
                command=lambda: on_delete(account.email),
                width=50,
                height=28,
                **get_button_style("text")
            )
            delete_btn.configure(text_color=COLORS["error"])
            delete_btn.grid(row=0, column=3, rowspan=2, padx=SPACING["sm"])

        # Make the whole row clickable
        if on_select:
            self.bind("<Button-1>", lambda e: on_select(account.email))
            info_frame.bind("<Button-1>", lambda e: on_select(account.email))


class AccountListPopup(ctk.CTkToplevel):
    """
    Popup window for managing saved accounts

    Features:
    - List all saved accounts with status
    - Click to switch accounts
    - Delete accounts
    """

    def __init__(
        self,
        parent,
        accounts: List[Account],
        current_email: Optional[str] = None,
        on_select: Optional[Callable[[str], None]] = None,
        on_delete: Optional[Callable[[str], None]] = None,
        on_close: Optional[Callable[[], None]] = None
    ):
        """
        Initialize account list popup

        Args:
            parent: Parent window
            accounts: List of Account objects
            current_email: Current account email (for highlighting)
            on_select: Callback when account is selected
            on_delete: Callback when delete is clicked
            on_close: Callback when popup is closed
        """
        super().__init__(parent)

        self._on_select = on_select
        self._on_delete = on_delete
        self._on_close = on_close
        self._accounts = accounts

        # Window configuration
        self.title("账号管理")
        self.geometry("450x400")
        self.resizable(False, True)
        self.minsize(400, 300)

        # Center on parent
        self.transient(parent)
        self.grab_set()

        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header_frame = ctk.CTkFrame(self, **get_frame_style("default"))
        header_frame.grid(row=0, column=0, sticky="ew", padx=SPACING["lg"], pady=(SPACING["lg"], SPACING["sm"]))
        header_frame.grid_columnconfigure(0, weight=1)

        title_label = ctk.CTkLabel(
            header_frame,
            text="账号管理",
            font=FONTS["heading_small"],
            text_color=COLORS["text_primary"]
        )
        title_label.grid(row=0, column=0, sticky="w")

        # Account count
        count_label = ctk.CTkLabel(
            header_frame,
            text=f"{len(accounts)} 个账号",
            font=FONTS["body_small"],
            text_color=COLORS["text_secondary"]
        )
        count_label.grid(row=0, column=1, sticky="e")

        # Close button
        close_btn = ctk.CTkButton(
            header_frame,
            text="✕",
            command=self._on_close_click,
            width=30,
            height=30,
            **get_button_style("text")
        )
        close_btn.grid(row=0, column=2, padx=(SPACING["sm"], 0))

        # Scrollable account list
        self.scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["surface_secondary"],
            corner_radius=8
        )
        self.scroll_frame.grid(row=1, column=0, sticky="nsew", padx=SPACING["lg"], pady=(0, SPACING["lg"]))
        self.scroll_frame.grid_columnconfigure(0, weight=1)

        # Populate accounts
        self._populate_accounts(accounts, current_email)

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_close_click)

    def _populate_accounts(self, accounts: List[Account], current_email: Optional[str]) -> None:
        """Populate account list"""
        if not accounts:
            # Empty state
            empty_label = ctk.CTkLabel(
                self.scroll_frame,
                text="暂无保存的账号\n\n点击「添加账号」开始",
                font=FONTS["body"],
                text_color=COLORS["text_secondary"],
                justify="center"
            )
            empty_label.grid(row=0, column=0, pady=SPACING["xl"])
            return

        for i, account in enumerate(accounts):
            is_current = current_email and account.email.lower() == current_email.lower()

            item = AccountItemWidget(
                self.scroll_frame,
                account=account,
                is_current=is_current,
                on_select=self._handle_select,
                on_delete=self._handle_delete
            )
            item.grid(row=i, column=0, sticky="ew", pady=SPACING["xs"])

    def _handle_select(self, email: str) -> None:
        """Handle account selection"""
        if self._on_select:
            self._on_select(email)
        self.destroy()

    def _handle_delete(self, email: str) -> None:
        """Handle account deletion request"""
        if self._on_delete:
            self._on_delete(email)
            # Don't close - will be refreshed by parent

    def _on_close_click(self) -> None:
        """Handle close button click"""
        if self._on_close:
            self._on_close()
        self.destroy()

    def refresh(self, accounts: List[Account], current_email: Optional[str] = None) -> None:
        """Refresh account list"""
        # Clear existing items
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        # Repopulate
        self._accounts = accounts
        self._populate_accounts(accounts, current_email)
