"""
Account Manager Module
Unified account management combining credentials and session handling

Features:
- Multi-account CRUD operations
- Account status aggregation
- Account switching logic
- Session lifecycle management
"""

from typing import Optional, List, Dict, TYPE_CHECKING
from datetime import datetime
import json
import threading
from pathlib import Path

from .credentials import CredentialsManager, CredentialSummary
from .session import SessionManager, SessionInfo
from ..models.account import Account, AccountStatus, SwitchResult
from ..models.family_info import FamilyInfo, FamilyMember
from ..utils.config import Config
from ..utils.logger import get_logger, log_operation_start, log_operation_success, log_operation_error

if TYPE_CHECKING:
    from .browser import BrowserManager
    from .family_manager import FamilyManager

logger = get_logger(__name__)


class AccountManager:
    """
    Unified Account Manager

    Integrates CredentialsManager and SessionManager to provide:
    - Account CRUD operations
    - Account status aggregation
    - Account switching logic
    """

    # Current account state file
    STATE_FILE = "account_state.json"
    FAMILY_INFO_CACHE_FILE = "family_info_cache.json"

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize account manager

        Args:
            config: Application configuration
        """
        self.config = config or Config.get_instance()
        self._credentials = CredentialsManager(self.config)
        self._sessions = SessionManager(self.config)
        self._current_account: Optional[str] = None

        # Family info cache (email -> FamilyInfo)
        self._family_info_cache: Dict[str, FamilyInfo] = {}
        self._family_info_lock = threading.Lock()

        # Load saved current account
        self._load_state()
        self._load_family_info_cache()
        
        # Sync existing accounts to family cache
        # This ensures all saved account emails are in the family member list
        self._sync_existing_accounts_to_cache()

    def _get_state_file(self) -> Path:
        """Get path to state file"""
        return Path(self.config.session.storage_dir) / self.STATE_FILE

    def _load_state(self) -> None:
        """Load saved account state"""
        state_file = self._get_state_file()
        if state_file.exists():
            try:
                with open(state_file, "r", encoding="utf-8") as f:
                    state = json.load(f)
                self._current_account = state.get("current_account")
                logger.debug(f"Loaded account state: current={self._current_account}")
            except Exception as e:
                logger.warning(f"Failed to load account state: {e}")

    def _save_state(self) -> None:
        """Save current account state"""
        state_file = self._get_state_file()
        try:
            state_file.parent.mkdir(parents=True, exist_ok=True)
            with open(state_file, "w", encoding="utf-8") as f:
                json.dump({"current_account": self._current_account}, f)
        except Exception as e:
            logger.warning(f"Failed to save account state: {e}")

    # ========== Account List Operations ==========

    def list_accounts(self) -> List[Account]:
        """
        List all accounts (merging credentials and session info)

        Returns:
            List of Account objects sorted by created_at (oldest first)
        """
        accounts = []

        # Get all saved credentials
        cred_summaries = self._credentials.list_credentials()

        # Get all sessions for quick lookup
        sessions = self._sessions.list_sessions()
        session_map = {s.email.lower(): s for s in sessions}

        for cred in cred_summaries:
            email_lower = cred.email.lower()
            session = session_map.get(email_lower)

            # Determine account status
            status = self._determine_status(cred, session)

            account = Account(
                email=cred.email,
                status=status,
                has_credentials=True,
                has_totp=cred.has_totp,
                has_session=session is not None,
                session_expires_at=session.expires_at if session else None,
                last_used=cred.last_used or (session.last_used if session else None),
                created_at=cred.created_at,
            )
            accounts.append(account)

        # Also check for sessions without credentials (edge case)
        cred_emails = {c.email.lower() for c in cred_summaries}
        for session in sessions:
            if session.email.lower() not in cred_emails:
                # Session exists but no credentials
                status = AccountStatus.LOGGED_IN if (session.is_valid and not session.is_expired) else AccountStatus.EXPIRED
                account = Account(
                    email=session.email,
                    status=status,
                    has_credentials=False,
                    has_totp=False,
                    has_session=True,
                    session_expires_at=session.expires_at,
                    last_used=session.last_used,
                    created_at=session.created_at,
                )
                accounts.append(account)

        # Sort by created_at (oldest first, as per user preference)
        accounts.sort(key=lambda x: x.created_at or datetime.min)
        return accounts

    def get_account(self, email: str) -> Optional[Account]:
        """
        Get single account details

        Args:
            email: Account email

        Returns:
            Account object or None if not found
        """
        email_lower = email.lower()
        for account in self.list_accounts():
            if account.email.lower() == email_lower:
                return account
        return None

    def _determine_status(
        self,
        cred: CredentialSummary,
        session: Optional[SessionInfo]
    ) -> AccountStatus:
        """Determine account status from credentials and session"""
        if session is None:
            return AccountStatus.SAVED

        if not session.is_valid:
            return AccountStatus.ERROR

        if session.is_expired:
            return AccountStatus.EXPIRED

        return AccountStatus.LOGGED_IN

    # ========== Account CRUD Operations ==========

    def add_account(
        self,
        email: str,
        password: str,
        totp_secret: Optional[str] = None,
        auto_add_to_family: bool = True
    ) -> bool:
        """
        Add or update account credentials

        Args:
            email: Account email
            password: Account password
            totp_secret: Optional TOTP secret
            auto_add_to_family: Whether to auto-add this email to family member list

        Returns:
            True if saved successfully
        """
        log_operation_start("Add account", email)
        result = self._credentials.save_credential(email, password, totp_secret)
        if result:
            log_operation_success("Add account", email)
            
            # Auto-add email to family member list for easy invitation
            if auto_add_to_family:
                self._add_email_to_family_cache(email)
        else:
            log_operation_error("Add account", None, email)
        return result
    
    def _add_email_to_family_cache(self, email: str) -> None:
        """
        Add an email to the family member cache
        
        This allows the email to be displayed in the family members list
        and easily invited to other family groups.
        
        Args:
            email: Email address to add
        """
        email_lower = email.lower()
        
        with self._family_info_lock:
            # Check if this email already has family info
            if email_lower in self._family_info_cache:
                # Already has family info, check if email is in members
                family_info = self._family_info_cache[email_lower]
                if not family_info.has_member(email):
                    # Add as manager (since this is the account owner)
                    family_info.members.append(FamilyMember(
                        email=email,
                        role="manager",
                        name=email.split('@')[0]
                    ))
                    family_info.updated_at = datetime.now()
            else:
                # Create new family info with this email as the only member
                self._family_info_cache[email_lower] = FamilyInfo(
                    members=[FamilyMember(
                        email=email,
                        role="manager",
                        name=email.split('@')[0]
                    )],
                    max_members=6,
                    owner_email=email,
                    updated_at=datetime.now()
                )
        
        self._save_family_info_cache()
        logger.debug(f"Added {email} to family member cache")

    def remove_account(self, email: str, remove_session: bool = False) -> bool:
        """
        Remove account (credentials and optionally session)

        Args:
            email: Account email
            remove_session: Whether to also remove session data (default: False per user preference)

        Returns:
            True if removed successfully
        """
        log_operation_start("Remove account", email)

        success = True

        # Delete credentials
        if self._credentials.has_credential(email):
            if not self._credentials.delete_credential(email):
                success = False

        # Delete session if requested
        if remove_session:
            if not self._sessions.delete_session(email):
                success = False

        # Clear current account if it was this one
        if self._current_account and self._current_account.lower() == email.lower():
            self._current_account = None
            self._save_state()

        if success:
            log_operation_success("Remove account", email)
        else:
            log_operation_error("Remove account", None, email)

        return success

    def update_credentials(
        self,
        email: str,
        password: Optional[str] = None,
        totp_secret: Optional[str] = None
    ) -> bool:
        """
        Update account credentials

        Args:
            email: Account email
            password: New password (None to keep existing)
            totp_secret: New TOTP secret (None to keep existing)

        Returns:
            True if updated successfully
        """
        cred = self._credentials.load_credential(email)
        if not cred:
            return False

        return self._credentials.save_credential(
            email,
            password or cred.password,
            totp_secret if totp_secret is not None else cred.totp_secret
        )

    # ========== Current Account Management ==========

    def get_current_account(self) -> Optional[str]:
        """Get current account email"""
        return self._current_account

    def set_current_account(self, email: str) -> None:
        """Set current account email"""
        self._current_account = email.lower()
        self._save_state()
        logger.info(f"Current account set to: {email}")

    def get_current_account_info(self) -> Optional[Account]:
        """Get current account info"""
        if self._current_account:
            return self.get_account(self._current_account)
        return None

    # ========== Session Management ==========

    def has_valid_session(self, email: str) -> bool:
        """Check if account has valid session"""
        return self._sessions.has_valid_session(email)

    def get_session_path(self, email: str) -> Path:
        """Get browser profile path for account"""
        return self._sessions.get_profile_path(email)

    def save_session(self, email: str) -> bool:
        """Save session metadata after login"""
        return self._sessions.save_session_metadata(email)

    def invalidate_session(self, email: str) -> None:
        """Mark session as invalid"""
        self._sessions.invalidate_session(email)

    # ========== Account Switching ==========

    def switch_account(
        self,
        email: str,
        browser: Optional["BrowserManager"] = None,
        force: bool = False
    ) -> SwitchResult:
        """
        Switch to specified account

        Args:
            email: Target account email
            browser: BrowserManager instance (if provided, will handle browser restart)
            force: Force switch even if browser is busy

        Returns:
            SwitchResult with status information
        """
        log_operation_start("Switch account", email)

        # Check if account exists
        account = self.get_account(email)
        if not account:
            return SwitchResult.error(f"账号不存在: {email}")

        # Check if browser is busy (has running operation)
        if browser and not force:
            # This will be checked by the caller (UI layer)
            # The UI should show confirmation dialog if browser is busy
            pass

        # Stop current browser session if running
        if browser and browser.is_running:
            try:
                browser.stop()
            except Exception as e:
                logger.warning(f"Error stopping browser: {e}")

        # Set new current account
        self.set_current_account(email)

        # Update last used time
        self._credentials.update_last_used(email)

        # Determine if login is needed
        needs_login = not self.has_valid_session(email)

        log_operation_success("Switch account", f"{email}, needs_login={needs_login}")

        return SwitchResult.ok(account, needs_login=needs_login)

    def get_credentials(self, email: str):
        """Get credentials for account (for login)"""
        return self._credentials.load_credential(email)

    def get_totp_code(self, email: str) -> Optional[str]:
        """Get current TOTP code for account"""
        return self._credentials.get_totp_code(email)

    # ========== Statistics ==========

    def get_account_count(self) -> int:
        """Get total number of accounts"""
        return len(self.list_accounts())

    def get_logged_in_count(self) -> int:
        """Get number of logged-in accounts"""
        return sum(1 for a in self.list_accounts() if a.is_logged_in)

    # ========== Family Info Management ==========

    def _get_family_cache_file(self) -> Path:
        """Get path to family info cache file"""
        return Path(self.config.session.storage_dir) / self.FAMILY_INFO_CACHE_FILE

    def _load_family_info_cache(self) -> None:
        """Load cached family info from disk"""
        cache_file = self._get_family_cache_file()
        if cache_file.exists():
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for email, info_data in data.items():
                    members = [
                        FamilyMember(
                            email=m.get("email", ""),
                            role=m.get("role", "member"),
                            name=m.get("name")
                        )
                        for m in info_data.get("members", [])
                    ]
                    self._family_info_cache[email.lower()] = FamilyInfo(
                        members=members,
                        max_members=info_data.get("max_members", 6),
                        owner_email=info_data.get("owner_email"),
                        updated_at=datetime.fromisoformat(info_data["updated_at"]) if info_data.get("updated_at") else datetime.now()
                    )
                logger.debug(f"Loaded family info cache for {len(self._family_info_cache)} accounts")
            except Exception as e:
                logger.warning(f"Failed to load family info cache: {e}")

    def _sync_existing_accounts_to_cache(self) -> None:
        """
        Sync existing saved accounts to family cache on startup
        
        This ensures all saved account emails appear in the family member list
        even if they were added before this feature was implemented.
        """
        try:
            cred_summaries = self._credentials.list_credentials()
            for cred in cred_summaries:
                self._add_email_to_family_cache(cred.email)
            if cred_summaries:
                logger.debug(f"Synced {len(cred_summaries)} existing accounts to family cache")
        except Exception as e:
            logger.warning(f"Failed to sync accounts to family cache: {e}")

    def _save_family_info_cache(self) -> None:
        """Save family info cache to disk"""
        cache_file = self._get_family_cache_file()
        try:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            data = {}
            for email, info in self._family_info_cache.items():
                data[email] = {
                    "members": [
                        {"email": m.email, "role": m.role, "name": m.name}
                        for m in info.members
                    ],
                    "max_members": info.max_members,
                    "owner_email": info.owner_email,
                    "updated_at": info.updated_at.isoformat()
                }
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"Failed to save family info cache: {e}")

    def get_family_info(self, email: str, force_refresh: bool = False) -> Optional[FamilyInfo]:
        """
        Get family info for an account (with caching)

        Args:
            email: Account email
            force_refresh: If True, bypass cache and fetch fresh data

        Returns:
            FamilyInfo object or None if not available
        """
        email_lower = email.lower()

        with self._family_info_lock:
            if not force_refresh and email_lower in self._family_info_cache:
                cached = self._family_info_cache[email_lower]
                # Check if cache is still fresh (less than 1 hour old)
                age = (datetime.now() - cached.updated_at).total_seconds()
                if age < 3600:  # 1 hour
                    return cached

        return self._family_info_cache.get(email_lower)

    def update_family_info(self, email: str, family_info: FamilyInfo) -> None:
        """
        Update cached family info for an account

        Args:
            email: Account email
            family_info: FamilyInfo to cache
        """
        email_lower = email.lower()
        with self._family_info_lock:
            self._family_info_cache[email_lower] = family_info
        self._save_family_info_cache()
        logger.debug(f"Updated family info for {email}: {family_info.member_count} members")

    def refresh_family_info_async(
        self,
        email: str,
        family_manager: "FamilyManager",
        callback: Optional[callable] = None
    ) -> None:
        """
        Refresh family info in background thread

        Args:
            email: Account email
            family_manager: FamilyManager instance to use
            callback: Optional callback(email, family_info) when done
        """
        def _refresh():
            try:
                log_operation_start("Refresh family info (async)", email)
                family_info = family_manager.get_family_members()
                if family_info:
                    self.update_family_info(email, family_info)
                    log_operation_success("Refresh family info (async)", f"{email}: {family_info.member_count} members")
                    if callback:
                        callback(email, family_info)
                else:
                    log_operation_error("Refresh family info (async)", None, f"{email}: Failed to get info")
                    if callback:
                        callback(email, None)
            except Exception as e:
                log_operation_error("Refresh family info (async)", e, email)
                if callback:
                    callback(email, None)

        thread = threading.Thread(target=_refresh, daemon=True)
        thread.start()

    def get_account_with_family_info(self, email: str) -> Optional[Account]:
        """
        Get account with family info populated

        Args:
            email: Account email

        Returns:
            Account with family_* fields populated
        """
        account = self.get_account(email)
        if not account:
            return None

        # Populate family info from cache
        family_info = self.get_family_info(email)
        if family_info:
            account.family_member_count = family_info.member_count
            account.family_max_members = family_info.max_members
            account.family_member_emails = family_info.member_emails
            account.family_info_updated_at = family_info.updated_at

        return account

    def list_accounts_with_family_info(self) -> List[Account]:
        """
        List all accounts with family info populated

        Returns:
            List of Account objects with family_* fields populated
        """
        accounts = self.list_accounts()
        for account in accounts:
            family_info = self.get_family_info(account.email)
            if family_info:
                account.family_member_count = family_info.member_count
                account.family_max_members = family_info.max_members
                account.family_member_emails = family_info.member_emails
                account.family_info_updated_at = family_info.updated_at
        return accounts

    def get_all_account_emails(self) -> List[str]:
        """
        Get all saved account emails
        
        This is useful for getting a list of emails that can be
        invited to family groups.
        
        Returns:
            List of email addresses from all saved accounts
        """
        return [account.email for account in self.list_accounts()]
    
    def sync_accounts_to_family_cache(self) -> None:
        """
        Sync all saved accounts to family member cache
        
        This ensures all saved account emails are available
        in the family member list for easy invitation.
        """
        accounts = self.list_accounts()
        for account in accounts:
            self._add_email_to_family_cache(account.email)
        logger.info(f"Synced {len(accounts)} accounts to family cache")


# Singleton instance
_account_manager: Optional[AccountManager] = None


def get_account_manager() -> AccountManager:
    """Get singleton account manager instance"""
    global _account_manager
    if _account_manager is None:
        _account_manager = AccountManager()
    return _account_manager
