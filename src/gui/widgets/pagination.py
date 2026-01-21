"""
Pagination Widget
Page navigation controls for list views
"""

import math
import customtkinter as ctk
from typing import Optional, Callable

from ..theme import (
    COLORS, FONTS, SPACING, CORNER_RADIUS,
    get_frame_style, get_button_style
)


class Pagination(ctk.CTkFrame):
    """
    Pagination control widget

    Features:
    - Previous/Next navigation buttons
    - Page number display
    - Configurable items per page
    - Page change callback
    """

    def __init__(
        self,
        parent,
        total_items: int = 0,
        items_per_page: int = 5,
        current_page: int = 1,
        on_page_change: Optional[Callable[[int], None]] = None,
        **kwargs
    ):
        """
        Initialize pagination widget

        Args:
            parent: Parent widget
            total_items: Total number of items
            items_per_page: Items shown per page
            current_page: Initial page number (1-indexed)
            on_page_change: Callback when page changes
        """
        super().__init__(parent, fg_color="transparent", **kwargs)

        self._total_items = total_items
        self._items_per_page = items_per_page
        self._current_page = current_page
        self._on_page_change = on_page_change

        self._create_widgets()
        self._update_display()

    def _create_widgets(self) -> None:
        """Create pagination UI elements"""
        # Center the pagination controls
        self.grid_columnconfigure(0, weight=1)

        controls_frame = ctk.CTkFrame(self, fg_color="transparent")
        controls_frame.grid(row=0, column=0)

        # Previous button
        self.prev_btn = ctk.CTkButton(
            controls_frame,
            text="◀ 上一页",
            font=FONTS["label"],
            fg_color="transparent",
            text_color=COLORS["primary"],
            hover_color=COLORS["primary_light"],
            corner_radius=CORNER_RADIUS["button_small"],
            width=80,
            height=32,
            command=self._go_previous
        )
        self.prev_btn.grid(row=0, column=0, padx=SPACING["xs"])

        # Page info label
        self.page_label = ctk.CTkLabel(
            controls_frame,
            text="",
            font=FONTS["body"],
            text_color=COLORS["text_primary"]
        )
        self.page_label.grid(row=0, column=1, padx=SPACING["md"])

        # Next button
        self.next_btn = ctk.CTkButton(
            controls_frame,
            text="下一页 ▶",
            font=FONTS["label"],
            fg_color="transparent",
            text_color=COLORS["primary"],
            hover_color=COLORS["primary_light"],
            corner_radius=CORNER_RADIUS["button_small"],
            width=80,
            height=32,
            command=self._go_next
        )
        self.next_btn.grid(row=0, column=2, padx=SPACING["xs"])

        # Item range label (below)
        self.range_label = ctk.CTkLabel(
            self,
            text="",
            font=FONTS["body_small"],
            text_color=COLORS["text_secondary"]
        )
        self.range_label.grid(row=1, column=0, pady=(SPACING["xs"], 0))

    def _update_display(self) -> None:
        """Update display based on current state"""
        total_pages = self.total_pages

        # Update page label
        if total_pages > 0:
            self.page_label.configure(text=f"第 {self._current_page} / {total_pages} 页")
        else:
            self.page_label.configure(text="暂无数据")

        # Update range label
        if self._total_items > 0:
            start = (self._current_page - 1) * self._items_per_page + 1
            end = min(self._current_page * self._items_per_page, self._total_items)
            self.range_label.configure(text=f"显示 {start}-{end} / 共 {self._total_items} 项")
        else:
            self.range_label.configure(text="")

        # Update button states
        self._update_button_states()

    def _update_button_states(self) -> None:
        """Enable/disable navigation buttons based on current page"""
        total_pages = self.total_pages

        # Previous button
        if self._current_page <= 1:
            self.prev_btn.configure(
                state="disabled",
                text_color=COLORS["text_disabled"]
            )
        else:
            self.prev_btn.configure(
                state="normal",
                text_color=COLORS["primary"]
            )

        # Next button
        if self._current_page >= total_pages:
            self.next_btn.configure(
                state="disabled",
                text_color=COLORS["text_disabled"]
            )
        else:
            self.next_btn.configure(
                state="normal",
                text_color=COLORS["primary"]
            )

    def _go_previous(self) -> None:
        """Go to previous page"""
        if self._current_page > 1:
            self._current_page -= 1
            self._update_display()
            if self._on_page_change:
                self._on_page_change(self._current_page)

    def _go_next(self) -> None:
        """Go to next page"""
        if self._current_page < self.total_pages:
            self._current_page += 1
            self._update_display()
            if self._on_page_change:
                self._on_page_change(self._current_page)

    # ===== Properties =====

    @property
    def total_pages(self) -> int:
        """Calculate total number of pages"""
        if self._total_items <= 0 or self._items_per_page <= 0:
            return 0
        return math.ceil(self._total_items / self._items_per_page)

    @property
    def current_page(self) -> int:
        """Get current page number"""
        return self._current_page

    @property
    def start_index(self) -> int:
        """Get start index for current page (0-indexed)"""
        return (self._current_page - 1) * self._items_per_page

    @property
    def end_index(self) -> int:
        """Get end index for current page (exclusive)"""
        return min(self._current_page * self._items_per_page, self._total_items)

    # ===== Public Methods =====

    def set_total_items(self, total: int) -> None:
        """Update total items count"""
        self._total_items = max(0, total)

        # Adjust current page if needed
        if self.total_pages > 0 and self._current_page > self.total_pages:
            self._current_page = self.total_pages

        self._update_display()

    def set_current_page(self, page: int) -> None:
        """Set current page number"""
        page = max(1, min(page, self.total_pages or 1))
        if page != self._current_page:
            self._current_page = page
            self._update_display()
            if self._on_page_change:
                self._on_page_change(self._current_page)

    def set_items_per_page(self, items: int) -> None:
        """Update items per page"""
        self._items_per_page = max(1, items)
        self._current_page = 1  # Reset to first page
        self._update_display()

    def reset(self) -> None:
        """Reset to first page"""
        self._current_page = 1
        self._update_display()

    def get_page_items(self, items: list) -> list:
        """
        Get items for current page from a list

        Args:
            items: Full list of items

        Returns:
            Slice of items for current page
        """
        return items[self.start_index:self.end_index]
