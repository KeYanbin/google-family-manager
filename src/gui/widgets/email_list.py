"""
Email List Widget
Custom widget for email list display and management
"""

import customtkinter as ctk
from typing import Optional, List, Callable
from tkinter import END

from ..theme import COLORS, FONTS, SPACING, get_frame_style, get_textbox_style
from ...models.member import Member, MemberStatus


class EmailListWidget(ctk.CTkFrame):
    """
    Email list display widget

    Features:
    - Display emails with status icons
    - Select/deselect emails
    - Visual feedback for operation results
    """

    def __init__(
        self,
        parent,
        on_selection_change: Optional[Callable[[List[Member]], None]] = None,
        **kwargs
    ):
        """
        Initialize email list widget

        Args:
            parent: Parent widget
            on_selection_change: Callback when selection changes
            **kwargs: Additional frame arguments
        """
        super().__init__(parent, **get_frame_style("default"), **kwargs)

        self._members: List[Member] = []
        self._on_selection_change = on_selection_change

        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Create scrollable frame
        self.scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=8
        )
        self.scroll_frame.grid(row=0, column=0, sticky="nsew")
        self.scroll_frame.grid_columnconfigure(0, weight=1)

        # Email item widgets
        self._item_widgets: List[EmailItemWidget] = []

    def set_members(self, members: List[Member]) -> None:
        """
        Set the member list

        Args:
            members: List of Member objects
        """
        self._members = members
        self._refresh_display()

    def get_members(self) -> List[Member]:
        """Get current member list"""
        return self._members

    def update_member(self, index: int, member: Member) -> None:
        """
        Update a specific member

        Args:
            index: Member index
            member: Updated member
        """
        if 0 <= index < len(self._members):
            self._members[index] = member
            if index < len(self._item_widgets):
                self._item_widgets[index].update_member(member)

    def _refresh_display(self) -> None:
        """Refresh the display with current members"""
        # Clear existing widgets
        for widget in self._item_widgets:
            widget.destroy()
        self._item_widgets.clear()

        # Create new widgets
        for i, member in enumerate(self._members):
            item = EmailItemWidget(
                self.scroll_frame,
                member,
                index=i
            )
            item.grid(row=i, column=0, sticky="ew", pady=1)
            self._item_widgets.append(item)

    def clear(self) -> None:
        """Clear all members"""
        self._members.clear()
        self._refresh_display()

    def get_selected(self) -> List[Member]:
        """Get selected members"""
        return [m for m in self._members if not m.is_completed]


class EmailItemWidget(ctk.CTkFrame):
    """Individual email item widget"""

    def __init__(
        self,
        parent,
        member: Member,
        index: int = 0,
        **kwargs
    ):
        """
        Initialize email item widget

        Args:
            parent: Parent widget
            member: Member object
            index: Item index
        """
        super().__init__(parent, fg_color="transparent", height=28, **kwargs)

        self._member = member
        self._index = index

        # Configure grid
        self.grid_columnconfigure(1, weight=1)

        # Status icon
        self.status_label = ctk.CTkLabel(
            self,
            text=member.status_icon,
            font=FONTS["body"],
            width=24
        )
        self.status_label.grid(row=0, column=0, padx=(SPACING["xs"], 0))

        # Email text
        self.email_label = ctk.CTkLabel(
            self,
            text=member.email,
            font=FONTS["body"],
            text_color=self._get_text_color(),
            anchor="w"
        )
        self.email_label.grid(row=0, column=1, sticky="w", padx=SPACING["xs"])

        # Status message
        if member.message:
            self.message_label = ctk.CTkLabel(
                self,
                text=member.message,
                font=FONTS["body_small"],
                text_color=COLORS["text_secondary"]
            )
            self.message_label.grid(row=0, column=2, padx=SPACING["xs"])

    def _get_text_color(self) -> str:
        """Get text color based on status"""
        status_colors = {
            MemberStatus.PENDING: COLORS["text_primary"],
            MemberStatus.PROCESSING: COLORS["primary"],
            MemberStatus.SUCCESS: COLORS["success"],
            MemberStatus.ALREADY_MEMBER: COLORS["text_secondary"],
            MemberStatus.ALREADY_INVITED: COLORS["text_secondary"],
            MemberStatus.INVALID_EMAIL: COLORS["warning"],
            MemberStatus.FAILED: COLORS["error"],
            MemberStatus.SKIPPED: COLORS["text_disabled"],
        }
        return status_colors.get(self._member.status, COLORS["text_primary"])

    def update_member(self, member: Member) -> None:
        """Update displayed member"""
        self._member = member
        self.status_label.configure(text=member.status_icon)
        self.email_label.configure(text_color=self._get_text_color())

        if hasattr(self, 'message_label'):
            if member.message:
                self.message_label.configure(text=member.message)
            else:
                self.message_label.configure(text="")
