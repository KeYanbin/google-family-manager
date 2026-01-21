"""
Member Data Model
Represents a family group member
"""

import re
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class MemberStatus(str, Enum):
    """Status of a member in the processing queue"""
    PENDING = "pending"           # Waiting to be processed
    PROCESSING = "processing"     # Currently being processed
    SUCCESS = "success"           # Successfully invited
    ALREADY_MEMBER = "already_member"  # Already in the family
    ALREADY_INVITED = "already_invited"  # Already has pending invite
    INVALID_EMAIL = "invalid_email"  # Invalid email format
    FAILED = "failed"             # Failed to invite
    SKIPPED = "skipped"           # Skipped (user action)


class Member(BaseModel):
    """
    Represents a family group member

    Attributes:
        email: Member's email address
        status: Current processing status
        message: Status message or error details
        processed_at: When the member was processed
        retry_count: Number of retry attempts
    """

    email: str = Field(..., min_length=1)
    status: MemberStatus = Field(default=MemberStatus.PENDING)
    message: Optional[str] = Field(default=None)
    processed_at: Optional[datetime] = Field(default=None)
    retry_count: int = Field(default=0)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        """Validate and normalize email address"""
        v = v.strip().lower()
        if not v:
            raise ValueError("Email cannot be empty")

        # Basic email format validation
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, v):
            raise ValueError(f"Invalid email format: {v}")

        return v

    def mark_processing(self) -> None:
        """Mark member as currently being processed"""
        self.status = MemberStatus.PROCESSING
        self.message = "Processing..."

    def mark_success(self, message: str = "Invitation sent") -> None:
        """Mark member as successfully invited"""
        self.status = MemberStatus.SUCCESS
        self.message = message
        self.processed_at = datetime.now()

    def mark_already_member(self) -> None:
        """Mark member as already in the family"""
        self.status = MemberStatus.ALREADY_MEMBER
        self.message = "Already a family member"
        self.processed_at = datetime.now()

    def mark_already_invited(self) -> None:
        """Mark member as already having a pending invite"""
        self.status = MemberStatus.ALREADY_INVITED
        self.message = "Already has pending invitation"
        self.processed_at = datetime.now()

    def mark_invalid(self, reason: str = "Invalid email format") -> None:
        """Mark member as having invalid email"""
        self.status = MemberStatus.INVALID_EMAIL
        self.message = reason
        self.processed_at = datetime.now()

    def mark_failed(self, error: str) -> None:
        """Mark member as failed"""
        self.status = MemberStatus.FAILED
        self.message = error
        self.processed_at = datetime.now()
        self.retry_count += 1

    def mark_skipped(self, reason: str = "Skipped by user") -> None:
        """Mark member as skipped"""
        self.status = MemberStatus.SKIPPED
        self.message = reason
        self.processed_at = datetime.now()

    def can_retry(self, max_retries: int = 3) -> bool:
        """Check if member can be retried"""
        return (
            self.status == MemberStatus.FAILED and
            self.retry_count < max_retries
        )

    def reset_for_retry(self) -> None:
        """Reset member for retry attempt"""
        self.status = MemberStatus.PENDING
        self.message = f"Retry attempt {self.retry_count + 1}"

    @property
    def is_completed(self) -> bool:
        """Check if member processing is completed"""
        return self.status in [
            MemberStatus.SUCCESS,
            MemberStatus.ALREADY_MEMBER,
            MemberStatus.ALREADY_INVITED,
            MemberStatus.INVALID_EMAIL,
            MemberStatus.SKIPPED
        ]

    @property
    def is_success(self) -> bool:
        """Check if member was successfully processed (including already member)"""
        return self.status in [
            MemberStatus.SUCCESS,
            MemberStatus.ALREADY_MEMBER,
            MemberStatus.ALREADY_INVITED
        ]

    @property
    def status_icon(self) -> str:
        """Get status icon for display"""
        icons = {
            MemberStatus.PENDING: "⏳",
            MemberStatus.PROCESSING: "🔄",
            MemberStatus.SUCCESS: "✅",
            MemberStatus.ALREADY_MEMBER: "👥",
            MemberStatus.ALREADY_INVITED: "📨",
            MemberStatus.INVALID_EMAIL: "⚠️",
            MemberStatus.FAILED: "❌",
            MemberStatus.SKIPPED: "⏭️"
        }
        return icons.get(self.status, "❓")


def parse_email_list(text: str) -> list[Member]:
    """
    Parse a text containing email addresses into Member objects

    Supports:
    - One email per line
    - Comma-separated emails
    - Semicolon-separated emails
    - Mixed formats

    Args:
        text: Text containing email addresses

    Returns:
        List of Member objects (duplicates removed)
    """
    # Normalize separators
    text = text.replace(",", "\n").replace(";", "\n")

    # Extract and deduplicate emails
    seen = set()
    members = []

    for line in text.splitlines():
        email = line.strip()
        if not email or email in seen:
            continue

        try:
            member = Member(email=email)
            seen.add(member.email)
            members.append(member)
        except ValueError:
            # Invalid email format - still add but mark as invalid
            member = Member.model_construct(
                email=email,
                status=MemberStatus.INVALID_EMAIL,
                message="Invalid email format"
            )
            seen.add(email)
            members.append(member)

    return members


def load_emails_from_file(file_path: str) -> list[Member]:
    """
    Load email addresses from a text file

    Args:
        file_path: Path to the text file

    Returns:
        List of Member objects
    """
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    return parse_email_list(content)
