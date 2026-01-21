"""
Tests for Models
"""

import pytest
from datetime import datetime


class TestMember:
    """Test cases for Member model"""

    def test_member_creation(self):
        """Test creating a member"""
        from src.models.member import Member

        member = Member(email="test@gmail.com")

        assert member.email == "test@gmail.com"
        assert member.status.value == "pending"
        assert member.retry_count == 0

    def test_member_email_normalization(self):
        """Test email normalization"""
        from src.models.member import Member

        member = Member(email="  TEST@Gmail.COM  ")

        assert member.email == "test@gmail.com"

    def test_member_invalid_email(self):
        """Test invalid email rejection"""
        from src.models.member import Member

        with pytest.raises(ValueError):
            Member(email="invalid-email")

    def test_member_mark_success(self):
        """Test marking member as success"""
        from src.models.member import Member, MemberStatus

        member = Member(email="test@gmail.com")
        member.mark_success()

        assert member.status == MemberStatus.SUCCESS
        assert member.processed_at is not None

    def test_member_mark_failed(self):
        """Test marking member as failed"""
        from src.models.member import Member, MemberStatus

        member = Member(email="test@gmail.com")
        member.mark_failed("Some error")

        assert member.status == MemberStatus.FAILED
        assert member.retry_count == 1
        assert "error" in member.message.lower()

    def test_member_can_retry(self):
        """Test retry logic"""
        from src.models.member import Member

        member = Member(email="test@gmail.com")
        member.mark_failed("Error")

        assert member.can_retry(max_retries=3) is True
        assert member.can_retry(max_retries=1) is False

    def test_member_is_completed(self):
        """Test completed status check"""
        from src.models.member import Member

        member = Member(email="test@gmail.com")
        assert member.is_completed is False

        member.mark_success()
        assert member.is_completed is True

    def test_member_status_icon(self):
        """Test status icon"""
        from src.models.member import Member

        member = Member(email="test@gmail.com")
        assert member.status_icon == "⏳"

        member.mark_success()
        assert member.status_icon == "✅"


class TestParseEmailList:
    """Test cases for parse_email_list function"""

    def test_parse_single_email(self):
        """Test parsing single email"""
        from src.models.member import parse_email_list

        result = parse_email_list("test@gmail.com")

        assert len(result) == 1
        assert result[0].email == "test@gmail.com"

    def test_parse_multiple_emails_newline(self):
        """Test parsing multiple emails with newlines"""
        from src.models.member import parse_email_list

        text = """
        user1@gmail.com
        user2@gmail.com
        user3@gmail.com
        """
        result = parse_email_list(text)

        assert len(result) == 3

    def test_parse_comma_separated(self):
        """Test parsing comma-separated emails"""
        from src.models.member import parse_email_list

        result = parse_email_list("a@gmail.com, b@gmail.com, c@gmail.com")

        assert len(result) == 3

    def test_parse_removes_duplicates(self):
        """Test duplicate removal"""
        from src.models.member import parse_email_list

        result = parse_email_list("test@gmail.com\ntest@gmail.com\ntest@gmail.com")

        assert len(result) == 1

    def test_parse_handles_invalid(self):
        """Test handling invalid emails"""
        from src.models.member import parse_email_list, MemberStatus

        result = parse_email_list("valid@gmail.com\ninvalid-email\nanother@gmail.com")

        assert len(result) == 3
        invalid = [m for m in result if m.status == MemberStatus.INVALID_EMAIL]
        assert len(invalid) == 1


class TestOperationResult:
    """Test cases for OperationResult model"""

    def test_success_result(self):
        """Test creating success result"""
        from src.models.result import OperationResult, InviteResult

        result = OperationResult.success("test@gmail.com")

        assert result.result == InviteResult.SUCCESS
        assert result.result.is_success is True

    def test_already_member_result(self):
        """Test already member result"""
        from src.models.result import OperationResult, InviteResult

        result = OperationResult.already_member("test@gmail.com")

        assert result.result == InviteResult.ALREADY_MEMBER
        assert result.result.is_success is True

    def test_result_to_log_string(self):
        """Test log string generation"""
        from src.models.result import OperationResult

        result = OperationResult.success("test@gmail.com", "Invitation sent")
        log_str = result.to_log_string()

        assert "test@gmail.com" in log_str
        assert "✅" in log_str


class TestBatchOperationResult:
    """Test cases for BatchOperationResult model"""

    def test_batch_result_creation(self):
        """Test creating batch result"""
        from src.models.result import BatchOperationResult

        batch = BatchOperationResult(total=10)

        assert batch.total == 10
        assert batch.processed == 0
        assert len(batch.results) == 0

    def test_batch_add_result(self):
        """Test adding results to batch"""
        from src.models.result import BatchOperationResult, OperationResult

        batch = BatchOperationResult(total=3)
        batch.add_result(OperationResult.success("a@gmail.com"))
        batch.add_result(OperationResult.success("b@gmail.com"))

        assert batch.processed == 2
        assert batch.success_count == 2

    def test_batch_progress_percentage(self):
        """Test progress percentage calculation"""
        from src.models.result import BatchOperationResult, OperationResult

        batch = BatchOperationResult(total=4)
        batch.add_result(OperationResult.success("a@gmail.com"))
        batch.add_result(OperationResult.success("b@gmail.com"))

        assert batch.progress_percentage == 50.0

    def test_batch_get_summary(self):
        """Test getting summary"""
        from src.models.result import BatchOperationResult, OperationResult

        batch = BatchOperationResult(total=3)
        batch.add_result(OperationResult.success("a@gmail.com"))
        batch.add_result(OperationResult.already_member("b@gmail.com"))
        batch.add_result(OperationResult.invalid_email("c@invalid"))
        batch.complete()

        summary = batch.get_summary()

        assert summary["total"] == 3
        assert summary["success"] == 1
        assert summary["already_member"] == 1
        assert summary["failed"] == 1
