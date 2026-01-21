"""
Account List Panel Widget
Complete account list with cards and pagination
"""

import customtkinter as ctk
from typing import Optional, Callable, List, Dict

from ..theme import (
    COLORS, FONTS, SPACING, CORNER_RADIUS,
    get_frame_style, get_button_style, get_label_style
)
from .account_card import AccountCard
from .pagination import Pagination
from ...models.account import Account


class AccountListPanel(ctk.CTkFrame):
    """
    Complete account list panel with cards and pagination

    Features:
    - Header with title and account count
    - Paginated list of AccountCard widgets
    - Add account button
    - Loading and empty states
    - Current account highlighting
    """

    def __init__(
        self,
        parent,
        accounts: Optional[List[Account]] = None,
        current_email: Optional[str] = None,
        items_per_page: int = 5,
        on_account_select: Optional[Callable[[str], None]] = None,
        on_add_click: Optional[Callable[[], None]] = None,
        on_delete_click: Optional[Callable[[str], None]] = None,
        on_refresh_click: Optional[Callable[[str], None]] = None,
        **kwargs
    ):
        """
        Initialize account list panel

        Args:
            parent: Parent widget
            accounts: List of Account objects
            current_email: Currently selected account email
            items_per_page: Number of accounts per page
            on_account_select: Callback when account is selected
            on_add_click: Callback when add button is clicked
            on_delete_click: Callback when delete is clicked
            on_refresh_click: Callback when refresh is clicked
        """
        # Merge kwargs with frame style, set minimum height
        frame_style = get_frame_style("card")
        super().__init__(parent, **frame_style, **kwargs)

        # Set minimum height to ensure visibility
        self.configure(height=200)
        self.grid_propagate(False)  # Prevent shrinking below min height

        self._accounts = accounts or []
        self._current_email = current_email
        self._items_per_page = items_per_page
        self._on_account_select = on_account_select
        self._on_add_click = on_add_click
        self._on_delete_click = on_delete_click
        self._on_refresh_click = on_refresh_click

        # Card widget references
        self._card_widgets: Dict[str, AccountCard] = {}
        self._is_loading = False

        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Create UI
        self._create_header()
        self._create_list_container()
        self._create_pagination()

        # Initial population
        self._refresh_cards()

    def _create_header(self) -> None:
        """Create header with title and add button"""
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=SPACING["md"], pady=SPACING["sm"])
        header_frame.grid_columnconfigure(1, weight=1)

        # Title
        title_label = ctk.CTkLabel(
            header_frame,
            text="账号列表",
            font=FONTS["heading_small"],
            text_color=COLORS["text_primary"]
        )
        title_label.grid(row=0, column=0, sticky="w")

        # Account count
        self.count_label = ctk.CTkLabel(
            header_frame,
            text="",
            font=FONTS["body_small"],
            text_color=COLORS["text_secondary"]
        )
        self.count_label.grid(row=0, column=1, sticky="w", padx=SPACING["sm"])

        # Add account button
        add_btn = ctk.CTkButton(
            header_frame,
            text="+ 添加账号",
            font=FONTS["label"],
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color="#FFFFFF",
            corner_radius=CORNER_RADIUS["button"],
            width=100,
            height=32,
            command=self._handle_add_click
        )
        add_btn.grid(row=0, column=2, sticky="e")

        self._update_count_label()

    def _create_list_container(self) -> None:
        """Create scrollable container for account cards"""
        # Container frame
        self.list_container = ctk.CTkFrame(self, fg_color="transparent")
        self.list_container.grid(row=1, column=0, sticky="nsew", padx=SPACING["md"], pady=(0, SPACING["sm"]))
        self.list_container.grid_columnconfigure(0, weight=1)

        # Loading indicator (hidden by default)
        self.loading_label = ctk.CTkLabel(
            self.list_container,
            text="加载中...",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"]
        )

        # Empty state label (hidden by default)
        self.empty_label = ctk.CTkLabel(
            self.list_container,
            text="暂无账号\n\n点击「添加账号」开始",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            justify="center"
        )

    def _create_pagination(self) -> None:
        """Create pagination controls"""
        self.pagination = Pagination(
            self,
            total_items=len(self._accounts),
            items_per_page=self._items_per_page,
            on_page_change=self._on_page_change
        )
        self.pagination.grid(row=2, column=0, sticky="ew", padx=SPACING["md"], pady=SPACING["sm"])

    def _refresh_cards(self) -> None:
        """Refresh account cards for current page"""
        # Clear existing cards
        for widget in self._card_widgets.values():
            widget.destroy()
        self._card_widgets.clear()

        # Hide loading/empty labels
        self.loading_label.grid_remove()
        self.empty_label.grid_remove()

        # Show loading state
        if self._is_loading:
            self.loading_label.grid(row=0, column=0, pady=SPACING["xl"])
            return

        # Show empty state
        if not self._accounts:
            self.empty_label.grid(row=0, column=0, pady=SPACING["xl"])
            return

        # Get accounts for current page
        page_accounts = self.pagination.get_page_items(self._accounts)

        # Create cards
        for i, account in enumerate(page_accounts):
            is_current = (
                self._current_email and
                account.email.lower() == self._current_email.lower()
            )
            # Current account should be expanded by default
            is_expanded = is_current

            card = AccountCard(
                self.list_container,
                account=account,
                is_current=is_current,
                is_expanded=is_expanded,
                on_select=self._handle_account_select,
                on_refresh=self._handle_refresh_click,
                on_delete=self._handle_delete_click
            )
            card.grid(row=i, column=0, sticky="ew", pady=SPACING["xs"])

            self._card_widgets[account.email.lower()] = card

    def _update_count_label(self) -> None:
        """Update account count label"""
        count = len(self._accounts)
        if count > 0:
            self.count_label.configure(text=f"共 {count} 个账号")
        else:
            self.count_label.configure(text="")

    def _on_page_change(self, page: int) -> None:
        """Handle page change"""
        self._refresh_cards()

    def _handle_account_select(self, email: str) -> None:
        """Handle account selection"""
        # Update current email
        old_email = self._current_email
        self._current_email = email

        # Update card states
        if old_email and old_email.lower() in self._card_widgets:
            self._card_widgets[old_email.lower()].set_current(False)
            self._card_widgets[old_email.lower()].collapse()

        if email.lower() in self._card_widgets:
            self._card_widgets[email.lower()].set_current(True)
            self._card_widgets[email.lower()].expand()

        # Callback
        if self._on_account_select:
            self._on_account_select(email)

    def _handle_add_click(self) -> None:
        """Handle add account button click"""
        if self._on_add_click:
            self._on_add_click()

    def _handle_delete_click(self, email: str) -> None:
        """Handle delete button click"""
        if self._on_delete_click:
            self._on_delete_click(email)

    def _handle_refresh_click(self, email: str) -> None:
        """Handle refresh button click"""
        if self._on_refresh_click:
            self._on_refresh_click(email)

    # ===== Public Methods =====

    def set_accounts(self, accounts: List[Account]) -> None:
        """Update account list"""
        self._accounts = accounts
        self.pagination.set_total_items(len(accounts))
        self._update_count_label()
        self._refresh_cards()

    def set_current_account(self, email: Optional[str]) -> None:
        """Set currently selected account"""
        if email == self._current_email:
            return

        old_email = self._current_email
        self._current_email = email

        # Update card states
        if old_email and old_email.lower() in self._card_widgets:
            self._card_widgets[old_email.lower()].set_current(False)
            self._card_widgets[old_email.lower()].collapse()

        if email and email.lower() in self._card_widgets:
            self._card_widgets[email.lower()].set_current(True)
            self._card_widgets[email.lower()].expand()

    def refresh_account(self, email: str, account: Account) -> None:
        """Refresh a specific account's data"""
        # Update in list
        for i, acc in enumerate(self._accounts):
            if acc.email.lower() == email.lower():
                self._accounts[i] = account
                break

        # Refresh display if on current page
        if email.lower() in self._card_widgets:
            self._refresh_cards()

    def set_loading(self, loading: bool) -> None:
        """Set loading state"""
        self._is_loading = loading
        self._refresh_cards()

    def get_current_account(self) -> Optional[str]:
        """Get currently selected account email"""
        return self._current_email

    def add_account(self, account: Account) -> None:
        """Add a new account to the list"""
        self._accounts.append(account)
        self.pagination.set_total_items(len(self._accounts))
        self._update_count_label()

        # Go to last page to show new account
        last_page = self.pagination.total_pages
        self.pagination.set_current_page(last_page)

    def remove_account(self, email: str) -> None:
        """Remove an account from the list"""
        self._accounts = [a for a in self._accounts if a.email.lower() != email.lower()]
        self.pagination.set_total_items(len(self._accounts))
        self._update_count_label()

        # Clear current if removed
        if self._current_email and self._current_email.lower() == email.lower():
            self._current_email = None

        self._refresh_cards()

    def set_enabled(self, enabled: bool) -> None:
        """Enable/disable the panel"""
        state = "normal" if enabled else "disabled"
        for card in self._card_widgets.values():
            # Would need to implement set_enabled on AccountCard
            pass
