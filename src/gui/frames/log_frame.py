"""
Log Frame Module
Operation log display with filtering, search, and auto-scroll

Requirements: 4.1, 4.3, 4.4, 4.5, 10.1, 10.3
"""

import customtkinter as ctk
from typing import Optional, List
from datetime import datetime

from ..theme import (
    COLORS, FONTS, SPACING,
    get_frame_style, get_textbox_style, get_button_style, get_entry_style,
    create_button, create_entry, create_frame, create_label
)
from ..models.log_entry import LogEntry, LogLevel
from ..accessibility import FocusIndicatorMixin, set_accessible_name
from ...utils.config import Config


class LogFrame(ctk.CTkFrame):
    """
    Operation log display frame with filtering and search.

    Features:
    - Real-time log display with color-coded severity levels
    - Auto-scroll to bottom (configurable)
    - Filter logs by severity level
    - Search functionality for finding specific entries
    - Log rotation (automatic trimming of old entries)
    - Clear button
    
    Requirements: 4.1, 4.3, 4.4, 4.5
    """

    # Maximum number of log entries to keep
    MAX_LINES = 1000

    def __init__(self, parent, config: Optional[Config] = None):
        """
        Initialize log frame

        Args:
            parent: Parent widget
            config: Application configuration
        """
        super().__init__(parent, **get_frame_style("card"))

        self.config = config or Config.get_instance()

        # State
        self._entries: List[LogEntry] = []
        self._auto_scroll = True
        self._filter_level: Optional[LogLevel] = None
        self._search_text: str = ""

        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Create UI
        self._create_header()
        self._create_content()

    def _create_header(self) -> None:
        """Create header with title, filter, search, and controls"""
        header_frame = create_frame(self, variant="default")
        header_frame.grid(row=0, column=0, sticky="ew", padx=SPACING["md"], pady=SPACING["sm"])
        header_frame.grid_columnconfigure(1, weight=1)

        # Title
        title_label = create_label(
            header_frame,
            variant="heading_small",
            text="📋 操作日志"
        )
        title_label.grid(row=0, column=0, sticky="w")

        # Filter and search frame
        filter_search_frame = create_frame(header_frame, variant="default")
        filter_search_frame.grid(row=0, column=1, sticky="e", padx=(SPACING["md"], 0))

        # Filter dropdown
        filter_label = create_label(
            filter_search_frame,
            variant="secondary",
            text="级别:"
        )
        filter_label.grid(row=0, column=0, padx=(0, SPACING["xs"]))

        self._filter_options = ["全部", "INFO", "SUCCESS", "WARNING", "ERROR"]
        self.filter_var = ctk.StringVar(value="全部")
        self.filter_dropdown = ctk.CTkOptionMenu(
            filter_search_frame,
            values=self._filter_options,
            variable=self.filter_var,
            command=self._on_filter_change,
            width=100,
            height=28,
            font=FONTS["body_small"],
            fg_color=COLORS["surface_secondary"],
            button_color=COLORS["surface_tertiary"],
            button_hover_color=COLORS["border"],
            dropdown_fg_color=COLORS["surface"],
            dropdown_hover_color=COLORS["primary_light"],
            text_color=COLORS["text_primary"]
        )
        self.filter_dropdown.grid(row=0, column=1, padx=(0, SPACING["sm"]))

        # Search entry
        self.search_entry = create_entry(
            filter_search_frame,
            placeholder_text="搜索日志...",
            width=150,
            height=28
        )
        self.search_entry.grid(row=0, column=2, padx=(0, SPACING["sm"]))
        self.search_entry.bind("<KeyRelease>", self._on_search_change)

        # Controls frame
        controls_frame = create_frame(header_frame, variant="default")
        controls_frame.grid(row=0, column=2, sticky="e")

        # Auto-scroll checkbox
        self.auto_scroll_var = ctk.BooleanVar(value=True)
        self.auto_scroll_check = ctk.CTkCheckBox(
            controls_frame,
            text="自动滚动",
            variable=self.auto_scroll_var,
            command=self._on_auto_scroll_change,
            font=FONTS["body_small"],
            checkbox_height=16,
            checkbox_width=16
        )
        self.auto_scroll_check.grid(row=0, column=0, padx=(0, SPACING["sm"]))

        # Clear button
        self.clear_button = create_button(
            controls_frame,
            variant="text",
            text="清空",
            command=self._on_clear_click,
            width=50,
            height=24
        )
        self.clear_button.grid(row=0, column=1)

    def _create_content(self) -> None:
        """Create log display area"""
        self.log_textbox = ctk.CTkTextbox(
            self,
            height=150,
            state="disabled",
            **get_textbox_style()
        )
        self.log_textbox.grid(
            row=1, column=0,
            sticky="nsew",
            padx=SPACING["md"],
            pady=(0, SPACING["md"])
        )

        # Configure text tags for coloring (Requirements: 4.1)
        self.log_textbox._textbox.tag_configure("success", foreground=COLORS["success"])
        self.log_textbox._textbox.tag_configure("warning", foreground=COLORS["warning"])
        self.log_textbox._textbox.tag_configure("error", foreground=COLORS["error"])
        self.log_textbox._textbox.tag_configure("info", foreground=COLORS["text_secondary"])
        self.log_textbox._textbox.tag_configure("timestamp", foreground=COLORS["text_disabled"])

        # Bind scroll events to detect manual scrolling (Requirements: 4.2)
        self.log_textbox._textbox.bind("<MouseWheel>", self._on_manual_scroll)
        self.log_textbox._textbox.bind("<Button-4>", self._on_manual_scroll)  # Linux scroll up
        self.log_textbox._textbox.bind("<Button-5>", self._on_manual_scroll)  # Linux scroll down
        self.log_textbox._textbox.bind("<ButtonRelease-1>", self._on_scrollbar_release)  # Scrollbar drag

    def _on_auto_scroll_change(self) -> None:
        """Handle auto-scroll checkbox change"""
        self._auto_scroll = self.auto_scroll_var.get()

    def _on_manual_scroll(self, event=None) -> None:
        """
        Handle manual scroll events (Requirements: 4.2)
        
        When user manually scrolls, check if they scrolled away from bottom.
        If so, pause auto-scroll. If they scroll back to bottom, re-enable it.
        
        Args:
            event: Scroll event
        """
        # Schedule check after scroll completes
        self.after(50, self._check_scroll_position)

    def _on_scrollbar_release(self, event=None) -> None:
        """
        Handle scrollbar drag release (Requirements: 4.2)
        
        Args:
            event: Button release event
        """
        self._check_scroll_position()

    def _check_scroll_position(self) -> None:
        """
        Check if scrolled to bottom and update auto-scroll state accordingly.
        
        If user is at bottom, re-enable auto-scroll.
        If user scrolled away from bottom, disable auto-scroll.
        
        Requirements: 4.2
        """
        if self._is_at_bottom():
            # User scrolled back to bottom, re-enable auto-scroll
            if not self._auto_scroll:
                self._auto_scroll = True
                self.auto_scroll_var.set(True)
        else:
            # User scrolled away from bottom, pause auto-scroll
            if self._auto_scroll:
                self._auto_scroll = False
                self.auto_scroll_var.set(False)

    def _is_at_bottom(self) -> bool:
        """
        Check if the textbox is scrolled to the bottom.
        
        Returns:
            True if at bottom (or near bottom), False otherwise
        """
        try:
            # Get the current scroll position (yview returns tuple of (top, bottom) fractions)
            yview = self.log_textbox._textbox.yview()
            # Consider "at bottom" if the bottom fraction is >= 0.99 (allowing small tolerance)
            return yview[1] >= 0.99
        except Exception:
            return True  # Default to True if we can't determine position

    def _on_clear_click(self) -> None:
        """Handle clear button click"""
        self.clear()

    def _on_filter_change(self, value: str) -> None:
        """
        Handle filter dropdown change (Requirements: 4.3)
        
        Args:
            value: Selected filter value
        """
        if value == "全部":
            self._filter_level = None
        else:
            try:
                self._filter_level = LogLevel(value.lower())
            except ValueError:
                self._filter_level = None
        
        self._refresh_display()

    def _on_search_change(self, event=None) -> None:
        """
        Handle search text change (Requirements: 4.4)
        
        Args:
            event: Key release event
        """
        self._search_text = self.search_entry.get()
        self._refresh_display()

    def _get_visible_entries(self) -> List[LogEntry]:
        """
        Get entries that pass current filter and search criteria.
        
        Returns:
            List of visible LogEntry objects
        """
        visible = []
        for entry in self._entries:
            if entry.matches_filter(self._filter_level) and entry.matches_search(self._search_text):
                visible.append(entry)
        return visible

    def _refresh_display(self) -> None:
        """Refresh the log display based on current filter and search"""
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", "end")
        
        visible_entries = self._get_visible_entries()
        
        for i, entry in enumerate(visible_entries):
            if i > 0:
                self.log_textbox.insert("end", "\n")
            
            # Insert formatted message with appropriate tag
            tag = entry.level.value
            self.log_textbox._textbox.insert("end", entry.formatted_with_icon, tag)
        
        # Auto-scroll
        if self._auto_scroll and visible_entries:
            self.log_textbox.see("end")
        
        self.log_textbox.configure(state="disabled")

    def _trim_old_entries(self) -> None:
        """
        Remove oldest entries when exceeding MAX_LINES (Requirements: 4.5)
        """
        while len(self._entries) > self.MAX_LINES:
            self._entries.pop(0)

    # ===== Public Methods =====

    def add_log(self, message: str, level: LogLevel = LogLevel.INFO) -> None:
        """
        Add a log message with specified level.

        Args:
            message: Message to add
            level: Log severity level
            
        Requirements: 4.1, 4.5
        """
        entry = LogEntry(message=message, level=level)
        self._entries.append(entry)
        
        # Trim old entries if needed (Requirements: 4.5)
        self._trim_old_entries()
        
        # Only update display if entry passes current filters
        if entry.matches_filter(self._filter_level) and entry.matches_search(self._search_text):
            self.log_textbox.configure(state="normal")
            
            # Add newline if not first visible entry
            visible_count = len(self._get_visible_entries())
            if visible_count > 1:
                self.log_textbox.insert("end", "\n")
            
            # Insert message with tag
            tag = entry.level.value
            self.log_textbox._textbox.insert("end", entry.formatted_with_icon, tag)
            
            # Auto-scroll
            if self._auto_scroll:
                self.log_textbox.see("end")
            
            self.log_textbox.configure(state="disabled")

    def add_success(self, message: str) -> None:
        """Add a success message"""
        self.add_log(message, LogLevel.SUCCESS)

    def add_warning(self, message: str) -> None:
        """Add a warning message"""
        self.add_log(message, LogLevel.WARNING)

    def add_error(self, message: str) -> None:
        """Add an error message"""
        self.add_log(message, LogLevel.ERROR)

    def add_info(self, message: str) -> None:
        """Add an info message"""
        self.add_log(message, LogLevel.INFO)

    def clear(self) -> None:
        """Clear all log messages"""
        self._entries.clear()
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", "end")
        self.log_textbox.configure(state="disabled")

    def get_logs(self) -> str:
        """Get all log content as string"""
        return self.log_textbox.get("0.0", "end")

    def get_entries(self) -> List[LogEntry]:
        """Get all log entries"""
        return self._entries.copy()

    def get_entry_count(self) -> int:
        """Get total number of log entries"""
        return len(self._entries)

    def set_filter(self, level: Optional[LogLevel]) -> None:
        """
        Set the filter level programmatically (Requirements: 4.3)
        
        Args:
            level: Minimum level to show, or None to show all
        """
        self._filter_level = level
        
        # Update dropdown to match
        if level is None:
            self.filter_var.set("全部")
        else:
            self.filter_var.set(level.value.upper())
        
        self._refresh_display()

    def search(self, text: str) -> None:
        """
        Set search text programmatically (Requirements: 4.4)
        
        Args:
            text: Text to search for
        """
        self._search_text = text
        self.search_entry.delete(0, "end")
        self.search_entry.insert(0, text)
        self._refresh_display()

    def export_logs(self, filepath: str) -> None:
        """
        Export all logs to a file.
        
        Args:
            filepath: Path to export file
        """
        with open(filepath, "w", encoding="utf-8") as f:
            for entry in self._entries:
                f.write(entry.formatted_with_icon + "\n")

    @property
    def auto_scroll(self) -> bool:
        """Get auto-scroll state"""
        return self._auto_scroll

    @auto_scroll.setter
    def auto_scroll(self, value: bool) -> None:
        """Set auto-scroll state"""
        self._auto_scroll = value
        self.auto_scroll_var.set(value)

    @property
    def filter_level(self) -> Optional[LogLevel]:
        """Get current filter level"""
        return self._filter_level

    @property
    def search_text(self) -> str:
        """Get current search text"""
        return self._search_text

    def scroll_to_bottom(self) -> None:
        """
        Scroll the log display to the bottom.
        
        Requirements: 4.2
        """
        self.log_textbox.see("end")

    def is_at_bottom(self) -> bool:
        """
        Check if the log display is scrolled to the bottom.
        
        Returns:
            True if at bottom, False otherwise
            
        Requirements: 4.2
        """
        return self._is_at_bottom()
