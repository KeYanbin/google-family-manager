"""
Main Application Class
CustomTkinter application entry point
"""

import customtkinter as ctk
from typing import Optional
from pathlib import Path

from .theme import setup_theme, apply_dpi_scaling, COLORS
from .main_window import MainWindow
from ..utils.config import Config
from ..utils.logger import setup_logger, get_logger

logger = get_logger(__name__)


class App(ctk.CTk):
    """
    Main Application Window

    Entry point for the Google Family Manager GUI application.
    Manages window lifecycle, theme, and main content.
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize the application

        Args:
            config: Application configuration (uses default if not provided)
        """
        super().__init__()

        # Load configuration
        self.config = config or Config.get_instance()

        # Setup logging
        log_file = self.config.get_log_file()
        setup_logger(
            level=self.config.logging.level,
            log_file=log_file,
            rotation=self.config.logging.rotation,
            retention=self.config.logging.retention
        )

        logger.info("Starting Google Family Manager")

        # Setup theme
        setup_theme(self.config.ui.theme)
        apply_dpi_scaling(self.config.ui.scaling)

        # Configure window
        self._setup_window()

        # Create main content
        self.main_window: Optional[MainWindow] = None
        self._create_content()

        # Bind window events
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _setup_window(self) -> None:
        """
        Configure main window properties.
        
        Requirements: 7.3 - Minimum window size enforcement
        """
        # Title
        self.title(f"{self.config.app.name} v{self.config.app.version}")

        # Size configuration
        width = self.config.ui.window_width
        height = self.config.ui.window_height
        
        # Minimum dimensions (Requirements: 7.3)
        self._min_width = 600
        self._min_height = 500

        # Center on screen
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2

        self.geometry(f"{width}x{height}+{x}+{y}")
        
        # Enforce minimum window size (Requirements: 7.3)
        self.minsize(self._min_width, self._min_height)
        
        # Bind configure event to enforce minimum size
        self.bind("<Configure>", self._on_window_configure)

        # Background color
        self.configure(fg_color=COLORS["surface_secondary"])

        # Try to set icon
        self._set_icon()

    def _on_window_configure(self, event) -> None:
        """
        Handle window configure events to enforce minimum size.
        
        Requirements: 7.3 - Minimum window size enforcement
        
        Args:
            event: Configure event
        """
        # Only process events for the main window
        if event.widget != self:
            return
            
        # Get current dimensions
        width = event.width
        height = event.height
        
        # Check if below minimum (edge case handling)
        needs_resize = False
        new_width = width
        new_height = height
        
        if width < self._min_width:
            new_width = self._min_width
            needs_resize = True
            
        if height < self._min_height:
            new_height = self._min_height
            needs_resize = True
            
        # Force resize if needed (handles edge cases)
        if needs_resize:
            self.geometry(f"{new_width}x{new_height}")

    def _set_icon(self) -> None:
        """Set application icon if available"""
        try:
            project_root = Config.get_project_root()
            icon_path = project_root / "resources" / "icons" / "app.ico"
            if icon_path.exists():
                self.iconbitmap(str(icon_path))
        except Exception as e:
            logger.debug(f"Could not set icon: {e}")

    def _create_content(self) -> None:
        """Create main window content"""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Create main window
        self.main_window = MainWindow(self, self.config)
        self.main_window.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)

    def _on_closing(self) -> None:
        """Handle window close event"""
        logger.info("Application closing")

        # Stop any running operations
        if self.main_window:
            self.main_window.stop_all_operations()

        # Destroy window
        self.destroy()

    def run(self) -> None:
        """Run the application main loop"""
        logger.info("Entering main loop")
        self.mainloop()


def create_app(config: Optional[Config] = None) -> App:
    """
    Factory function to create the application

    Args:
        config: Optional configuration

    Returns:
        App instance
    """
    return App(config)
