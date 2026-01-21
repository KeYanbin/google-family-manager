"""
Configuration Management Module
Centralized configuration loading and management
"""

import json
import os
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field
from dotenv import load_dotenv


class BrowserConfig(BaseModel):
    """Browser automation configuration"""
    use_system_edge: bool = True
    headless: bool = False
    timeout: int = 30000
    slow_mo: int = 100


class OperationConfig(BaseModel):
    """Operation timing configuration"""
    min_delay: int = 2
    max_delay: int = 5
    max_retries: int = 3
    retry_delay: int = 5


class SpooferConfig(BaseModel):
    """
    Anti-detection Spoofer configuration.

    This configuration provides module-level control over each Spoofer module.

    Attributes:
        enabled: Global enable/disable switch for the whole Spoofer system.
        modules: Per-module enable/disable mapping, keyed by spoofer name.
            - Missing keys default to enabled (forward-compatible).
            - Set a module name to False to disable that spoofer only.
    """

    enabled: bool = True
    modules: dict = Field(default_factory=dict)


class BehaviorConfig(BaseModel):
    """
    Human-like behavior simulation configuration (login flow only).

    Phase 1 only defines the configuration surface area so later phases can
    implement realistic input timing during the Google login process.

    Attributes:
        enabled: Global enable/disable switch for behavior simulation.
        min_delay: Minimum sleep between high-level user actions (seconds).
        max_delay: Maximum sleep between high-level user actions (seconds).
        typing_delay_min: Minimum per-character delay when simulating typing (seconds).
        typing_delay_max: Maximum per-character delay when simulating typing (seconds).
    """

    enabled: bool = True
    min_delay: float = 0.3
    max_delay: float = 1.2
    typing_delay_min: float = 0.05
    typing_delay_max: float = 0.18


class SessionConfig(BaseModel):
    """Session management configuration"""
    storage_dir: str = "data/sessions"
    auto_refresh: bool = True
    max_age_hours: int = 24


class LoggingConfig(BaseModel):
    """Logging configuration"""
    level: str = "INFO"
    file: str = "logs/app.log"
    rotation: str = "10 MB"
    retention: str = "7 days"


class UIConfig(BaseModel):
    """UI appearance configuration"""
    theme: str = "dark"
    scaling: float = 1.0
    window_width: int = 800
    window_height: int = 700


class AppConfig(BaseModel):
    """Application metadata configuration"""
    name: str = "Google Family Manager"
    version: str = "1.0.0"
    mode: str = "standard"  # standard or advanced
    language: str = "zh-CN"


class Config(BaseModel):
    """Main configuration container"""
    app: AppConfig = Field(default_factory=AppConfig)
    browser: BrowserConfig = Field(default_factory=BrowserConfig)
    operation: OperationConfig = Field(default_factory=OperationConfig)
    spoofers: SpooferConfig = Field(default_factory=SpooferConfig)
    behavior: BehaviorConfig = Field(default_factory=BehaviorConfig)
    session: SessionConfig = Field(default_factory=SessionConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    ui: UIConfig = Field(default_factory=UIConfig)

    _instance: Optional["Config"] = None
    _config_path: Optional[Path] = None

    class Config:
        """Pydantic config"""
        extra = "allow"

    @classmethod
    def get_project_root(cls) -> Path:
        """Get the project root directory"""
        # Navigate up from src/utils/config.py to project root (3 levels up)
        # src/utils/config.py -> src/utils -> src -> project_root
        current_file = Path(__file__).resolve()
        return current_file.parent.parent.parent

    @classmethod
    def load(cls, config_path: Optional[str] = None) -> "Config":
        """
        Load configuration from file and environment variables

        Args:
            config_path: Optional path to settings.json

        Returns:
            Config instance
        """
        project_root = cls.get_project_root()

        # Load .env file if exists
        env_file = project_root / "config" / ".env"
        if env_file.exists():
            load_dotenv(env_file)

        # Determine config file path
        if config_path:
            settings_path = Path(config_path)
        else:
            settings_path = project_root / "config" / "settings.json"

        # Load from JSON file
        config_data = {}
        if settings_path.exists():
            with open(settings_path, "r", encoding="utf-8") as f:
                config_data = json.load(f)

        # Override with environment variables
        config_data = cls._apply_env_overrides(config_data)

        # Create config instance
        instance = cls(**config_data)
        cls._instance = instance
        cls._config_path = settings_path

        return instance

    @classmethod
    def get_instance(cls) -> "Config":
        """Get the singleton config instance"""
        if cls._instance is None:
            cls._instance = cls.load()
        return cls._instance

    @classmethod
    def _apply_env_overrides(cls, config_data: dict) -> dict:
        """Apply environment variable overrides to config"""
        # App mode
        if os.getenv("APP_MODE"):
            config_data.setdefault("app", {})["mode"] = os.getenv("APP_MODE")

        # Logging level
        if os.getenv("LOG_LEVEL"):
            config_data.setdefault("logging", {})["level"] = os.getenv("LOG_LEVEL")

        # Browser settings
        if os.getenv("USE_SYSTEM_EDGE"):
            config_data.setdefault("browser", {})["use_system_edge"] = (
                os.getenv("USE_SYSTEM_EDGE", "").lower() == "true"
            )

        if os.getenv("HEADLESS"):
            config_data.setdefault("browser", {})["headless"] = (
                os.getenv("HEADLESS", "").lower() == "true"
            )

        # Operation delays
        if os.getenv("MIN_DELAY"):
            config_data.setdefault("operation", {})["min_delay"] = int(os.getenv("MIN_DELAY"))

        if os.getenv("MAX_DELAY"):
            config_data.setdefault("operation", {})["max_delay"] = int(os.getenv("MAX_DELAY"))

        # Session settings
        if os.getenv("SESSION_DIR"):
            config_data.setdefault("session", {})["storage_dir"] = os.getenv("SESSION_DIR")

        return config_data

    def save(self, path: Optional[str] = None) -> None:
        """Save current configuration to file"""
        save_path = Path(path) if path else self._config_path
        if save_path:
            with open(save_path, "w", encoding="utf-8") as f:
                json.dump(self.model_dump(), f, indent=4, ensure_ascii=False)

    def get_session_dir(self) -> Path:
        """Get absolute path to session storage directory"""
        project_root = self.get_project_root()
        return project_root / self.session.storage_dir

    def get_log_file(self) -> Path:
        """Get absolute path to log file"""
        project_root = self.get_project_root()
        return project_root / self.logging.file

    def is_advanced_mode(self) -> bool:
        """Check if running in advanced mode"""
        return self.app.mode == "advanced"
