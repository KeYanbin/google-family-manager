# Automation Package
"""DrissionPage-based browser automation for Google services"""

# Use lazy imports to avoid DrissionPage dependency when importing subpackages
# This allows tests to import src.automation.spoofers without requiring DrissionPage

__all__ = [
    "BrowserManager",
    "SessionManager",
    "CredentialsManager",
    "GoogleAuthStateMachine",
    "FamilyManager",
    "AccountManager"
]


def __getattr__(name: str):
    """Lazy import automation components to avoid DrissionPage dependency on subpackage imports."""
    if name == "BrowserManager":
        from .browser import BrowserManager
        return BrowserManager
    elif name == "SessionManager":
        from .session import SessionManager
        return SessionManager
    elif name == "CredentialsManager":
        from .credentials import CredentialsManager
        return CredentialsManager
    elif name == "GoogleAuthStateMachine":
        from .google_auth import GoogleAuthStateMachine
        return GoogleAuthStateMachine
    elif name == "FamilyManager":
        from .family_manager import FamilyManager
        return FamilyManager
    elif name == "AccountManager":
        from .account_manager import AccountManager
        return AccountManager
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
