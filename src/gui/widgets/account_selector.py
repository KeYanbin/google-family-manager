"""
Account Selector Section Module
Account selection dropdown with management buttons
"""

import customtkinter as ctk
from typing import Optional, Callable, List

from ..theme import (
    COLORS, FONTS, SPACING,
    get_frame_style, get_button_style, get_label_style
)
from ...models.account import Account, AccountStatus


class AccountSelectorSection(ctk.CTkFrame):
    """
    Account selector section for LoginFrame

    Features:
    - Dropdown to select current account
    - Status indicator showing current account state
    - Add account button
    - Manage accounts button
    """

    def __init__(
        self,
        parent,
        accounts: Optional[List[Account]] = None,
        current_email: Optional[str] = None,
        on_account_select: Optional[Callable[[str], None]] = None,
        on_add_click: Optional[Callable[[], None]] = None,
        on_manage_click: Optional[Callable[[], None]] = None
    ):
        """
        Initialize account selector section

        Args:
            parent: Parent widget
            accounts: List of available accounts
            current_email: Currently selected account email
            on_account_select: Callback when account is selected from dropdown
            on_add_click: Callback when add button is clicked
            on_manage_click: Callback when manage button is clicked
        """
        super().__init__(parent, **get_frame_style("section"))

        self._accounts = accounts or []
        self._current_email = current_email
        self._on_account_select = on_account_select
        self._on_add_click = on_add_click
        self._on_manage_click = on_manage_click

        # Configure grid
        self.grid_columnconfigure(1, weight=1)

        # Label
        label = ctk.CTkLabel(
            self,
            text="当前账号:",
            font=FONTS["label"],
            text_color=COLORS["text_secondary"]
        )
        label.grid(row=0, column=0, padx=SPACING["sm"], pady=SPACING["sm"])

        # Account dropdown
        self._account_var = ctk.StringVar(value=self._get_display_value())
        self.account_dropdown = ctk.CTkComboBox(
            self,
            values=self._get_dropdown_values(),
            variable=self._account_var,
            command=self._on_dropdown_change,
            width=200,
            font=FONTS["body"],
            dropdown_font=FONTS["body"],
            border_width=1,
            border_color=COLORS["border"],
            button_color=COLORS["surface_tertiary"],
            button_hover_color=COLORS["border"]
        )
        self.account_dropdown.grid(row=0, column=1, sticky="ew", padx=SPACING["sm"], pady=SPACING["sm"])

        # Status indicator
        self.status_indicator = ctk.CTkLabel(
            self,
            text="",
            font=("Segoe UI", 10),
            text_color=COLORS["text_secondary"],
            width=100
        )
        self.status_indicator.grid(row=1, column=1, sticky="w", padx=SPACING["sm"], pady=(0, SPACING["sm"]))

        # Button frame
        button_frame = ctk.CTkFrame(self, **get_frame_style("default"))
        button_frame.grid(row=0, column=2, rowspan=2, padx=SPACING["sm"], pady=SPACING["sm"])

        # Add account button
        add_btn = ctk.CTkButton(
            button_frame,
            text="+ 添加",
            command=self._handle_add_click,
            width=60,
            height=28,
            **get_button_style("text")
        )
        add_btn.grid(row=0, column=0, padx=(0, SPACING["xs"]))

        # Manage button
        manage_btn = ctk.CTkButton(
            button_frame,
            text="管理",
            command=self._handle_manage_click,
            width=50,
            height=28,
            **get_button_style("text")
        )
        manage_btn.grid(row=0, column=1)

        # Update status indicator
        self._update_status_indicator()

    def _get_dropdown_values(self) -> List[str]:
        """Get dropdown values from accounts"""
        if not self._accounts:
            return ["-- 无账号 --"]
        return [account.email for account in self._accounts]

    def _get_display_value(self) -> str:
        """Get display value for dropdown"""
        if self._current_email:
            return self._current_email
        if self._accounts:
            return self._accounts[0].email
        return "-- 无账号 --"

    def _get_current_account(self) -> Optional[Account]:
        """Get current account object"""
        if not self._current_email or not self._accounts:
            return None
        for account in self._accounts:
            if account.email.lower() == self._current_email.lower():
                return account
        return None

    def _update_status_indicator(self) -> None:
        """Update status indicator based on current account"""
        account = self._get_current_account()
        if account:
            self.status_indicator.configure(
                text=f"{account.status_icon} {account.status_text}",
                text_color=account.status_color
            )
        else:
            self.status_indicator.configure(
                text="",
                text_color=COLORS["text_secondary"]
            )

    def _on_dropdown_change(self, value: str) -> None:
        """Handle dropdown selection change"""
        if value == "-- 无账号 --":
            return

        if value != self._current_email:
            self._current_email = value
            self._update_status_indicator()
            if self._on_account_select:
                self._on_account_select(value)

    def _handle_add_click(self) -> None:
        """Handle add button click"""
        if self._on_add_click:
            self._on_add_click()

    def _handle_manage_click(self) -> None:
        """Handle manage button click"""
        if self._on_manage_click:
            self._on_manage_click()

    # ===== Public Methods =====

    def set_accounts(self, accounts: List[Account]) -> None:
        """Update available accounts"""
        self._accounts = accounts
        self.account_dropdown.configure(values=self._get_dropdown_values())

        # If current email no longer in list, clear it
        if self._current_email:
            emails = [a.email.lower() for a in accounts]
            if self._current_email.lower() not in emails:
                self._current_email = None

        self._account_var.set(self._get_display_value())
        self._update_status_indicator()

    def set_current_account(self, email: Optional[str]) -> None:
        """Set current account"""
        self._current_email = email
        self._account_var.set(self._get_display_value())
        self._update_status_indicator()

    def get_current_account(self) -> Optional[str]:
        """Get currently selected account email"""
        return self._current_email

    def refresh(self) -> None:
        """Refresh the selector (re-read accounts from manager)"""
        self._update_status_indicator()

    def set_enabled(self, enabled: bool) -> None:
        """Enable/disable the selector"""
        state = "normal" if enabled else "disabled"
        self.account_dropdown.configure(state=state)
