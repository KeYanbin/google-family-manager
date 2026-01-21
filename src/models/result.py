"""
Operation Result Models
Structured result types for invite operations
"""

from enum import Enum
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field


class InviteResult(str, Enum):
    """
    Result status for a single invite operation

    Values:
    - SUCCESS: Invitation sent successfully
    - ALREADY_MEMBER: Target is already a family member
    - ALREADY_INVITED: Invitation already pending
    - INVALID_EMAIL: Email format is invalid
    - BLOCKED: Operation blocked by Google (rate limit, etc.)
    - NEED_MANUAL: Requires manual intervention
    - UNKNOWN: Unknown error occurred
    """

    SUCCESS = "success"
    ALREADY_MEMBER = "already_member"
    ALREADY_INVITED = "already_invited"
    INVALID_EMAIL = "invalid_email"
    BLOCKED = "blocked"
    NEED_MANUAL = "need_manual"
    UNKNOWN = "unknown"

    @property
    def is_success(self) -> bool:
        """Check if result indicates success (including already member)"""
        return self in [
            InviteResult.SUCCESS,
            InviteResult.ALREADY_MEMBER,
            InviteResult.ALREADY_INVITED
        ]

    @property
    def icon(self) -> str:
        """Get display icon for this result"""
        icons = {
            InviteResult.SUCCESS: "✅",
            InviteResult.ALREADY_MEMBER: "👥",
            InviteResult.ALREADY_INVITED: "📨",
            InviteResult.INVALID_EMAIL: "⚠️",
            InviteResult.BLOCKED: "🚫",
            InviteResult.NEED_MANUAL: "👆",
            InviteResult.UNKNOWN: "❓"
        }
        return icons.get(self, "❓")

    @property
    def description(self) -> str:
        """Get human-readable description"""
        descriptions = {
            InviteResult.SUCCESS: "Invitation sent",
            InviteResult.ALREADY_MEMBER: "Already a family member",
            InviteResult.ALREADY_INVITED: "Already has pending invitation",
            InviteResult.INVALID_EMAIL: "Invalid email format",
            InviteResult.BLOCKED: "Blocked by Google",
            InviteResult.NEED_MANUAL: "Manual intervention required",
            InviteResult.UNKNOWN: "Unknown error"
        }
        return descriptions.get(self, "Unknown")


class OperationResult(BaseModel):
    """
    Complete result for an invite operation

    Attributes:
        email: Target email address
        result: Result status
        message: Detailed message
        timestamp: When the operation completed
        screenshot_path: Path to failure screenshot (if captured)
        retry_count: Number of attempts made
    """

    email: str
    result: InviteResult
    message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    screenshot_path: Optional[str] = None
    retry_count: int = 0

    @classmethod
    def success(cls, email: str, message: str = "Invitation sent") -> "OperationResult":
        """Create a success result"""
        return cls(email=email, result=InviteResult.SUCCESS, message=message)

    @classmethod
    def already_member(cls, email: str) -> "OperationResult":
        """Create an already member result"""
        return cls(
            email=email,
            result=InviteResult.ALREADY_MEMBER,
            message="This user is already a family member"
        )

    @classmethod
    def already_invited(cls, email: str) -> "OperationResult":
        """Create an already invited result"""
        return cls(
            email=email,
            result=InviteResult.ALREADY_INVITED,
            message="An invitation has already been sent to this user"
        )

    @classmethod
    def invalid_email(cls, email: str, reason: str = "") -> "OperationResult":
        """Create an invalid email result"""
        message = f"Invalid email format: {reason}" if reason else "Invalid email format"
        return cls(email=email, result=InviteResult.INVALID_EMAIL, message=message)

    @classmethod
    def blocked(cls, email: str, reason: str = "") -> "OperationResult":
        """Create a blocked result"""
        message = f"Operation blocked: {reason}" if reason else "Operation blocked by Google"
        return cls(email=email, result=InviteResult.BLOCKED, message=message)

    @classmethod
    def need_manual(cls, email: str, reason: str = "") -> "OperationResult":
        """Create a need manual intervention result"""
        message = f"Manual intervention required: {reason}" if reason else "Manual intervention required"
        return cls(email=email, result=InviteResult.NEED_MANUAL, message=message)

    @classmethod
    def unknown_error(cls, email: str, error: str = "") -> "OperationResult":
        """Create an unknown error result"""
        message = f"Unknown error: {error}" if error else "Unknown error occurred"
        return cls(email=email, result=InviteResult.UNKNOWN, message=message)

    def to_log_string(self) -> str:
        """Convert to log-friendly string"""
        return f"{self.result.icon} {self.email} - {self.message or self.result.description}"


class BatchOperationResult(BaseModel):
    """
    Summary result for a batch operation

    Attributes:
        total: Total number of operations
        results: Individual operation results
        started_at: When the batch started
        completed_at: When the batch completed
        stopped: Whether the batch was stopped early
    """

    total: int = 0
    results: List[OperationResult] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    stopped: bool = False

    def add_result(self, result: OperationResult) -> None:
        """Add an operation result"""
        self.results.append(result)

    def complete(self, stopped: bool = False) -> None:
        """Mark the batch as completed"""
        self.completed_at = datetime.now()
        self.stopped = stopped

    @property
    def processed(self) -> int:
        """Number of processed operations"""
        return len(self.results)

    @property
    def success_count(self) -> int:
        """Number of successful operations"""
        return sum(1 for r in self.results if r.result == InviteResult.SUCCESS)

    @property
    def already_member_count(self) -> int:
        """Number of already member results"""
        return sum(1 for r in self.results if r.result == InviteResult.ALREADY_MEMBER)

    @property
    def already_invited_count(self) -> int:
        """Number of already invited results"""
        return sum(1 for r in self.results if r.result == InviteResult.ALREADY_INVITED)

    @property
    def failed_count(self) -> int:
        """Number of failed operations"""
        return sum(1 for r in self.results if not r.result.is_success)

    @property
    def progress_percentage(self) -> float:
        """Current progress as percentage"""
        if self.total == 0:
            return 0.0
        return (self.processed / self.total) * 100

    @property
    def duration_seconds(self) -> float:
        """Duration of the batch operation in seconds"""
        end = self.completed_at or datetime.now()
        return (end - self.started_at).total_seconds()

    def get_summary(self) -> dict:
        """Get operation summary statistics"""
        return {
            "total": self.total,
            "processed": self.processed,
            "success": self.success_count,
            "already_member": self.already_member_count,
            "already_invited": self.already_invited_count,
            "failed": self.failed_count,
            "progress": self.progress_percentage,
            "duration": self.duration_seconds,
            "stopped": self.stopped
        }

    def get_summary_text(self) -> str:
        """Get human-readable summary"""
        summary = self.get_summary()
        status = "Stopped" if self.stopped else "Completed"
        return (
            f"{status}: {summary['processed']}/{summary['total']} processed\n"
            f"✅ Success: {summary['success']}\n"
            f"👥 Already member: {summary['already_member']}\n"
            f"📨 Already invited: {summary['already_invited']}\n"
            f"❌ Failed: {summary['failed']}\n"
            f"⏱️ Duration: {summary['duration']:.1f}s"
        )
