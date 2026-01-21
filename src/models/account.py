"""
Account Data Model
Unified account entity combining credentials and session information
"""

from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


class AccountStatus(Enum):
    """Account status enumeration"""
    LOGGED_IN = "logged_in"       # Session is valid and active
    SAVED = "saved"               # Credentials saved, needs login
    EXPIRED = "expired"           # Session expired, needs re-login
    ERROR = "error"               # Login failed / abnormal state

    @property
    def description(self) -> str:
        """Get human-readable description"""
        descriptions = {
            AccountStatus.LOGGED_IN: "已登录",
            AccountStatus.SAVED: "已保存",
            AccountStatus.EXPIRED: "会话过期",
            AccountStatus.ERROR: "异常状态",
        }
        return descriptions.get(self, "未知状态")

    @property
    def color(self) -> str:
        """Get status color (for UI display)"""
        colors = {
            AccountStatus.LOGGED_IN: "#4CAF50",   # Green
            AccountStatus.SAVED: "#9E9E9E",       # Gray
            AccountStatus.EXPIRED: "#FF9800",     # Orange
            AccountStatus.ERROR: "#F44336",       # Red
        }
        return colors.get(self, "#9E9E9E")

    @property
    def icon(self) -> str:
        """Get status icon character"""
        icons = {
            AccountStatus.LOGGED_IN: "●",   # Filled circle
            AccountStatus.SAVED: "○",       # Empty circle
            AccountStatus.EXPIRED: "◐",     # Half circle
            AccountStatus.ERROR: "✕",       # X mark
        }
        return icons.get(self, "○")


@dataclass
class Account:
    """
    Unified account entity

    Combines information from CredentialsManager and SessionManager
    to provide a complete view of account state.
    """
    email: str
    status: AccountStatus
    has_credentials: bool = False      # Has saved credentials
    has_totp: bool = False             # Has TOTP secret configured
    has_session: bool = False          # Has browser session
    session_expires_at: Optional[datetime] = None
    last_used: Optional[datetime] = None
    created_at: Optional[datetime] = None

    # Family group information
    family_member_count: int = 0                                    # Current family member count
    family_max_members: int = 6                                     # Max members (Google default: 6)
    family_member_emails: List[str] = field(default_factory=list)   # Member email list
    family_info_updated_at: Optional[datetime] = None               # Last update time

    @property
    def display_name(self) -> str:
        """Get display name (username part of email)"""
        return self.email.split('@')[0]

    @property
    def domain(self) -> str:
        """Get email domain"""
        parts = self.email.split('@')
        return parts[1] if len(parts) > 1 else ""

    @property
    def status_icon(self) -> str:
        """Get status icon for display"""
        return self.status.icon

    @property
    def status_color(self) -> str:
        """Get status color for display"""
        return self.status.color

    @property
    def status_text(self) -> str:
        """Get status text for display"""
        return self.status.description

    @property
    def is_logged_in(self) -> bool:
        """Check if account is currently logged in"""
        return self.status == AccountStatus.LOGGED_IN

    @property
    def needs_login(self) -> bool:
        """Check if account needs login"""
        return self.status in (AccountStatus.SAVED, AccountStatus.EXPIRED)

    @property
    def family_slots_remaining(self) -> int:
        """Get remaining available slots in family group"""
        return max(0, self.family_max_members - self.family_member_count)

    @property
    def family_slots_display(self) -> str:
        """Get formatted display string like '3/6 位置剩余'"""
        return f"{self.family_slots_remaining}/{self.family_max_members} 位置剩余"

    @property
    def family_slots_color(self) -> str:
        """Get color based on remaining slots"""
        remaining = self.family_slots_remaining
        if remaining >= 3:
            return "#34A853"  # Green - plenty of space
        elif remaining >= 1:
            return "#FBBC05"  # Yellow/Orange - limited space
        else:
            return "#EA4335"  # Red - full

    def format_last_used(self) -> str:
        """
        Format last used time as human-readable string

        Examples: "刚刚", "2小时前", "昨天", "3天前"
        """
        if not self.last_used:
            return "从未使用"

        now = datetime.now()
        delta = now - self.last_used

        if delta.total_seconds() < 60:
            return "刚刚"
        elif delta.total_seconds() < 3600:
            minutes = int(delta.total_seconds() / 60)
            return f"{minutes}分钟前"
        elif delta.total_seconds() < 86400:
            hours = int(delta.total_seconds() / 3600)
            return f"{hours}小时前"
        elif delta.days == 1:
            return "昨天"
        elif delta.days < 7:
            return f"{delta.days}天前"
        elif delta.days < 30:
            weeks = delta.days // 7
            return f"{weeks}周前"
        else:
            return self.last_used.strftime("%Y-%m-%d")

    def __repr__(self) -> str:
        return f"Account(email={self.email!r}, status={self.status.name})"


@dataclass
class SwitchResult:
    """Result of account switch operation"""
    success: bool
    needs_login: bool = False
    error_message: Optional[str] = None
    account: Optional[Account] = None

    @classmethod
    def ok(cls, account: Account, needs_login: bool = False) -> "SwitchResult":
        """Create successful switch result"""
        return cls(success=True, needs_login=needs_login, account=account)

    @classmethod
    def error(cls, message: str) -> "SwitchResult":
        """Create error switch result"""
        return cls(success=False, error_message=message)
