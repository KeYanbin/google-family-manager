"""
Family Info Data Model
Represents Google Family Group information including members
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


@dataclass
class FamilyMember:
    """
    Represents a single member in the family group

    Attributes:
        email: Member's email address
        role: Member role ('manager' or 'member')
        name: Display name (if available)
        avatar_url: Profile picture URL (if available)
    """
    email: str
    role: str = "member"  # 'manager' or 'member'
    name: Optional[str] = None
    avatar_url: Optional[str] = None

    @property
    def is_manager(self) -> bool:
        """Check if this member is a manager/admin"""
        return self.role.lower() in ("manager", "admin", "owner")

    @property
    def role_display(self) -> str:
        """Get localized role display text"""
        if self.is_manager:
            return "管理员"
        return "成员"

    @property
    def role_icon(self) -> str:
        """Get role indicator icon"""
        return "●" if self.is_manager else "○"

    def __repr__(self) -> str:
        return f"FamilyMember(email={self.email!r}, role={self.role!r})"


@dataclass
class FamilyInfo:
    """
    Represents Google Family Group information

    Attributes:
        members: List of family members
        max_members: Maximum allowed members (Google default: 6)
        owner_email: Email of the family group owner/manager
        updated_at: When this info was last fetched
    """
    members: List[FamilyMember] = field(default_factory=list)
    max_members: int = 6
    owner_email: Optional[str] = None
    updated_at: datetime = field(default_factory=datetime.now)

    @property
    def member_count(self) -> int:
        """Get current member count"""
        return len(self.members)

    @property
    def slots_remaining(self) -> int:
        """Get remaining available slots"""
        return max(0, self.max_members - self.member_count)

    @property
    def slots_display(self) -> str:
        """Get formatted slots display string"""
        return f"{self.slots_remaining}/{self.max_members} 位置剩余"

    @property
    def is_full(self) -> bool:
        """Check if family group is full"""
        return self.member_count >= self.max_members

    @property
    def member_emails(self) -> List[str]:
        """Get list of all member emails"""
        return [m.email for m in self.members]

    def get_manager(self) -> Optional[FamilyMember]:
        """Get the family group manager"""
        for member in self.members:
            if member.is_manager:
                return member
        return None

    def has_member(self, email: str) -> bool:
        """Check if email is already a member"""
        email_lower = email.lower()
        return any(m.email.lower() == email_lower for m in self.members)

    def __repr__(self) -> str:
        return f"FamilyInfo(members={self.member_count}, remaining={self.slots_remaining})"
