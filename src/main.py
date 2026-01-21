"""
Google Family Manager - Main Entry Point
"""

import sys
from pathlib import Path

# Add src to path for imports
src_path = Path(__file__).parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path.parent))

from src.gui.app import App, create_app
from src.utils.config import Config
from src.utils.logger import setup_logger, get_logger


def main():
    """Main entry point for the application"""
    try:
        # Load configuration
        config = Config.load()

        # Setup logging
        log_file = config.get_log_file()
        log_file.parent.mkdir(parents=True, exist_ok=True)

        setup_logger(
            level=config.logging.level,
            log_file=log_file,
            rotation=config.logging.rotation,
            retention=config.logging.retention,
            enable_gui_sink=True
        )

        logger = get_logger(__name__)
        logger.info("=" * 50)
        logger.info(f"Starting {config.app.name} v{config.app.version}")
        logger.info("=" * 50)

        # Create and run application
        app = create_app(config)
        app.run()

        logger.info("Application closed normally")

    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
