"""
Account Card Widget
Displays a single account with status, family info, and expandable details

Refactored: Using pure pack layout to fix rendering issues
"""

import customtkinter as ctk
from typing import Optional, Callable, List

from ..theme import (
    COLORS, FONTS, SPACING, CORNER_RADIUS,
    get_frame_style, get_button_style, get_label_style
)
from ...models.account import Account


class AccountCard(ctk.CTkFrame):
    """
    Card widget displaying account information

    Features:
    - Account email and status display
    - Family group slots indicator (text-based for stability)
    - Expandable details section showing member emails
    - Action buttons (select, refresh, delete)

    Layout: Pure pack-based layout for CustomTkinter compatibility
    """

    def __init__(
        self,
        parent,
        account: Account,
        is_current: bool = False,
        is_expanded: bool = False,
        on_select: Optional[Callable[[str], None]] = None,
        on_refresh: Optional[Callable[[str], None]] = None,
        on_delete: Optional[Callable[[str], None]] = None,
        **kwargs
    ):
        """
        Initialize account card

        Args:
            parent: Parent widget
            account: Account data to display
            is_current: Whether this is the currently selected account
            is_expanded: Whether details section is expanded by default
            on_select: Callback when account is selected
            on_refresh: Callback when refresh is clicked
            on_delete: Callback when delete is clicked
        """
        # Card styling
        fg_color = COLORS["primary_light"] if is_current else COLORS["surface"]
        border_color = COLORS["primary"] if is_current else COLORS["border"]

        super().__init__(
            parent,
            fg_color=fg_color,
            corner_radius=CORNER_RADIUS["card"],
            border_width=1,
            border_color=border_color,
            **kwargs
        )

        self._account = account
        self._is_current = is_current
        self._is_expanded = is_expanded
        self._on_select = on_select
        self._on_refresh = on_refresh
        self._on_delete = on_delete

        # Create UI using pack layout
        self._create_header()
        self._create_details()

        # Bind hover effects
        self._bind_hover_events()

        # Set initial expansion state
        if not is_expanded:
            self.details_frame.pack_forget()

    def _create_header(self) -> None:
        """Create the always-visible header section using pack layout"""
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.pack(fill="x", padx=SPACING["md"], pady=SPACING["sm"])

        # ===== Left part: Status dot + Account info =====
        left_part = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        left_part.pack(side="left", fill="y")

        # Status indicator (colored dot) - fixed width
        status_dot = ctk.CTkLabel(
            left_part,
            text=self._account.status_icon,
            font=("Segoe UI", 16),
            text_color=self._account.status_color,
            width=24,
            anchor="center"
        )
        status_dot.pack(side="left", padx=(0, SPACING["sm"]))

        # Info stack (email + status text, vertical)
        info_stack = ctk.CTkFrame(left_part, fg_color="transparent")
        info_stack.pack(side="left", fill="y")

        # Email label
        email_label = ctk.CTkLabel(
            info_stack,
            text=self._account.email,
            font=FONTS["heading_small"],
            text_color=COLORS["text_primary"],
            anchor="w"
        )
        email_label.pack(anchor="w")

        # Status text
        status_text = ctk.CTkLabel(
            info_stack,
            text=self._account.status_text,
            font=FONTS["body_small"],
            text_color=COLORS["text_secondary"],
            anchor="w"
        )
        status_text.pack(anchor="w")

        # ===== Right part: Slots display + Expand button =====
        right_part = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        right_part.pack(side="right", fill="y")

        # Expand/collapse button (rightmost)
        self.expand_btn = ctk.CTkButton(
            right_part,
            text="▼ 详情",
            font=FONTS["body_small"],
            fg_color="transparent",
            text_color=COLORS["primary"],
            hover_color=COLORS["primary_light"],
            corner_radius=8,
            width=70,
            height=28,
            command=self._toggle_expand
        )
        self.expand_btn.pack(side="right", padx=(SPACING["xs"], 0))

        # Slots display (text-based for stability)
        slots_text = self._create_slots_text()
        slots_color = self._account.family_slots_color

        slots_label = ctk.CTkLabel(
            right_part,
            text=slots_text,
            font=FONTS["body_small"],
            text_color=slots_color
        )
        slots_label.pack(side="right", padx=SPACING["sm"])

    def _create_slots_text(self) -> str:
        """Generate slots display text like: ●●●○○○ 3/6"""
        occupied = self._account.family_member_count
        total = self._account.family_max_members

        filled = "●" * occupied
        empty = "○" * (total - occupied)

        return f"{filled}{empty}  {occupied}/{total}"

    def _create_details(self) -> None:
        """Create the expandable details section using pack layout"""
        self.details_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.details_frame.pack(fill="x", padx=SPACING["md"], pady=(0, SPACING["sm"]))

        # Separator line
        separator = ctk.CTkFrame(
            self.details_frame,
            fg_color=COLORS["border"],
            height=1
        )
        separator.pack(fill="x", pady=(0, SPACING["sm"]))

        # Members section
        if self._account.family_member_emails:
            members_label = ctk.CTkLabel(
                self.details_frame,
                text="家庭组成员",
                font=FONTS["label"],
                text_color=COLORS["text_primary"],
                anchor="w"
            )
            members_label.pack(anchor="w", pady=(0, SPACING["xs"]))

            # Member list frame
            members_frame = ctk.CTkFrame(
                self.details_frame,
                fg_color=COLORS["surface_secondary"],
                corner_radius=8
            )
            members_frame.pack(fill="x", pady=(0, SPACING["sm"]))

            for i, email in enumerate(self._account.family_member_emails):
                self._create_member_row(members_frame, email, is_manager=(i == 0))
        else:
            # No members info
            no_info_label = ctk.CTkLabel(
                self.details_frame,
                text="暂无家庭组成员信息，点击刷新获取",
                font=FONTS["body_small"],
                text_color=COLORS["text_secondary"],
                anchor="w"
            )
            no_info_label.pack(anchor="w", pady=SPACING["xs"])

        # Action buttons
        self._create_action_buttons()

    def _create_member_row(self, parent, email: str, is_manager: bool) -> None:
        """Create a single member row using pack layout"""
        row_frame = ctk.CTkFrame(parent, fg_color="transparent", height=32)
        row_frame.pack(fill="x", padx=SPACING["sm"], pady=SPACING["xs"])
        row_frame.pack_propagate(False)  # Keep fixed height

        # Role indicator dot
        dot_text = "●" if is_manager else "○"
        dot_color = COLORS["primary"] if is_manager else COLORS["text_secondary"]

        dot_label = ctk.CTkLabel(
            row_frame,
            text=dot_text,
            font=("Segoe UI", 10),
            text_color=dot_color,
            width=16
        )
        dot_label.pack(side="left")

        # Email label
        email_label = ctk.CTkLabel(
            row_frame,
            text=email,
            font=FONTS["body"],
            text_color=COLORS["text_primary"],
            anchor="w"
        )
        email_label.pack(side="left", fill="x", expand=True, padx=SPACING["xs"])

        # Role badge
        role_text = "[管理员]" if is_manager else "[成员]"
        role_label = ctk.CTkLabel(
            row_frame,
            text=role_text,
            font=FONTS["body_small"],
            text_color=COLORS["text_secondary"]
        )
        role_label.pack(side="right")

    def _create_action_buttons(self) -> None:
        """Create action buttons using pack layout"""
        buttons_frame = ctk.CTkFrame(self.details_frame, fg_color="transparent")
        buttons_frame.pack(anchor="w", pady=(SPACING["xs"], 0))

        # Select/Login button (only if not current)
        if not self._is_current:
            select_btn = ctk.CTkButton(
                buttons_frame,
                text="选择此账号",
                font=FONTS["label"],
                fg_color=COLORS["primary"],
                hover_color=COLORS["primary_hover"],
                text_color="#FFFFFF",
                corner_radius=CORNER_RADIUS["button"],
                width=100,
                height=32,
                command=self._handle_select
            )
            select_btn.pack(side="left", padx=(0, SPACING["xs"]))

        # Refresh button
        refresh_btn = ctk.CTkButton(
            buttons_frame,
            text="刷新",
            font=FONTS["label"],
            fg_color="transparent",
            text_color=COLORS["primary"],
            hover_color=COLORS["primary_light"],
            border_width=1,
            border_color=COLORS["primary"],
            corner_radius=CORNER_RADIUS["button_small"],
            width=80,
            height=32,
            command=self._handle_refresh
        )
        refresh_btn.pack(side="left", padx=(0, SPACING["xs"]))

        # Delete button
        delete_btn = ctk.CTkButton(
            buttons_frame,
            text="删除",
            font=FONTS["label"],
            fg_color="transparent",
            text_color=COLORS["error"],
            hover_color=COLORS["error_light"],
            corner_radius=CORNER_RADIUS["button_small"],
            width=60,
            height=32,
            command=self._handle_delete
        )
        delete_btn.pack(side="left")

    def _toggle_expand(self) -> None:
        """Toggle expansion state"""
        self._is_expanded = not self._is_expanded

        if self._is_expanded:
            # Show details after header
            self.details_frame.pack(
                fill="x",
                padx=SPACING["md"],
                pady=(0, SPACING["sm"]),
                after=self.header_frame
            )
            self.expand_btn.configure(text="▲ 收起")
        else:
            # Hide details
            self.details_frame.pack_forget()
            self.expand_btn.configure(text="▼ 详情")

    def _bind_hover_events(self) -> None:
        """Bind hover effects"""
        def on_enter(event):
            if not self._is_current:
                self.configure(
                    fg_color=COLORS["surface_secondary"],
                    border_color=COLORS["primary"]
                )

        def on_leave(event):
            if not self._is_current:
                self.configure(
                    fg_color=COLORS["surface"],
                    border_color=COLORS["border"]
                )

        # Bind to card and header
        self.bind("<Enter>", on_enter)
        self.bind("<Leave>", on_leave)
        self.header_frame.bind("<Enter>", on_enter)
        self.header_frame.bind("<Leave>", on_leave)

    def _handle_select(self) -> None:
        """Handle select button click"""
        if self._on_select:
            self._on_select(self._account.email)

    def _handle_refresh(self) -> None:
        """Handle refresh button click"""
        if self._on_refresh:
            self._on_refresh(self._account.email)

    def _handle_delete(self) -> None:
        """Handle delete button click"""
        if self._on_delete:
            self._on_delete(self._account.email)

    # ===== Public Methods =====

    def update_account(self, account: Account) -> None:
        """Update displayed account data"""
        self._account = account
        # For simplicity, would need to recreate widget
        # In production, update individual labels

    def set_current(self, is_current: bool) -> None:
        """Update current selection state"""
        self._is_current = is_current
        if is_current:
            self.configure(
                fg_color=COLORS["primary_light"],
                border_color=COLORS["primary"]
            )
        else:
            self.configure(
                fg_color=COLORS["surface"],
                border_color=COLORS["border"]
            )

    def expand(self) -> None:
        """Expand details section"""
        if not self._is_expanded:
            self._toggle_expand()

    def collapse(self) -> None:
        """Collapse details section"""
        if self._is_expanded:
            self._toggle_expand()

    @property
    def account(self) -> Account:
        """Get the account data"""
        return self._account

    @property
    def is_expanded(self) -> bool:
        """Check if details are expanded"""
        return self._is_expanded
