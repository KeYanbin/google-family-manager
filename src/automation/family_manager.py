"""
Family Manager Module
Automated family group member management

使用 DrissionPage 同步 API，无需 async/await
集成行为模拟系统，提供更自然的操作延迟
"""

import time
import random
from typing import Optional, Callable, List
from datetime import datetime

from DrissionPage import ChromiumPage
from DrissionPage.errors import ElementNotFoundError

from .browser import BrowserManager
from .locators.family_page import FamilyPageLocators
from .spoofers.behavior import HumanDelay
from ..models.member import Member, MemberStatus
from ..models.family_info import FamilyInfo, FamilyMember
from ..models.result import InviteResult, OperationResult, BatchOperationResult
from ..utils.config import Config
from ..utils.logger import (
    get_logger, log_operation_start, log_operation_success,
    log_operation_error, log_member_result
)
from ..utils.errors import AppError

logger = get_logger(__name__)


class FamilyManager:
    """
    Automated Google Family Group member management

    Features:
    - Idempotent invite operations
    - Automatic error detection and classification
    - Random delay for human-like behavior
    - Batch processing with progress callbacks
    """

    def __init__(
        self,
        browser_manager: BrowserManager,
        config: Optional[Config] = None
    ):
        """
        Initialize family manager

        Args:
            browser_manager: Browser manager instance
            config: Application configuration
        """
        self.browser = browser_manager
        self.config = config or Config.get_instance()

        # State
        self._is_running = False
        self._stop_requested = False
        self._current_batch: Optional[BatchOperationResult] = None

        # Human-like delay module (reuses behavior config for natural timing)
        self._human_delay: Optional[HumanDelay] = None
        if self.config.behavior.enabled:
            # Use operation config delays for family operations
            self._human_delay = HumanDelay(
                min_delay=float(self.config.operation.min_delay),
                max_delay=float(self.config.operation.max_delay),
            )

        # Callbacks
        self._on_progress: Optional[Callable[[int, int], None]] = None
        self._on_member_result: Optional[Callable[[Member, OperationResult], None]] = None
        self._on_error: Optional[Callable[[AppError], None]] = None

    @property
    def is_running(self) -> bool:
        """Check if batch operation is running"""
        return self._is_running

    def set_callbacks(
        self,
        on_progress: Optional[Callable[[int, int], None]] = None,
        on_member_result: Optional[Callable[[Member, OperationResult], None]] = None,
        on_error: Optional[Callable[[AppError], None]] = None
    ) -> None:
        """
        Set callback functions

        Args:
            on_progress: Called with (current, total) on progress update
            on_member_result: Called with (member, result) after each invite
            on_error: Called when an error occurs
        """
        self._on_progress = on_progress
        self._on_member_result = on_member_result
        self._on_error = on_error

    def navigate_to_family_page(self) -> bool:
        """
        Navigate to Google Family Group page

        Returns:
            True if navigation successful and page loaded
        """
        page = self.browser.page
        if not page:
            raise AppError("Browser page not available")

        log_operation_start("Navigate to family page")

        try:
            page.get(FamilyPageLocators.FAMILY_URL)

            # Wait for page to load
            time.sleep(2)

            # Check for login required
            for selector in FamilyPageLocators.LOGIN_REQUIRED.all_selectors():
                try:
                    ele = page.ele(selector, timeout=2)
                    if ele:
                        log_operation_error("Navigate to family page", None, "Login required")
                        return False
                except ElementNotFoundError:
                    continue
                except Exception:
                    continue

            # Check for page loaded
            for selector in FamilyPageLocators.PAGE_LOADED.all_selectors():
                try:
                    ele = page.ele(selector, timeout=5)
                    if ele:
                        log_operation_success("Navigate to family page")
                        return True
                except ElementNotFoundError:
                    continue
                except Exception:
                    continue

            # Check for no family group
            for selector in FamilyPageLocators.NO_FAMILY_MESSAGE.all_selectors():
                try:
                    ele = page.ele(selector, timeout=2)
                    if ele:
                        log_operation_error("Navigate to family page", None, "No family group exists")
                        return False
                except ElementNotFoundError:
                    continue
                except Exception:
                    continue

            log_operation_error("Navigate to family page", None, "Page state unknown")
            return False

        except Exception as e:
            log_operation_error("Navigate to family page", e)
            return False

    def invite_member(self, email: str) -> OperationResult:
        """
        Invite a single member to the family group

        This is an idempotent operation - if the member is already invited
        or is already a member, it will return the appropriate status.

        Args:
            email: Email address to invite

        Returns:
            OperationResult with status and details
        """
        page = self.browser.page
        if not page:
            return OperationResult.unknown_error(email, "Browser page not available")

        log_operation_start("Invite member", email)

        try:
            # Step 1: Click invite button
            invite_clicked = self._click_invite_button(page)
            if not invite_clicked:
                return OperationResult.unknown_error(email, "Could not find invite button")

            # Step 2: Wait for dialog and enter email
            email_entered = self._enter_email(page, email)
            if not email_entered:
                return OperationResult.unknown_error(email, "Could not enter email")

            # Step 3: Send invite
            invite_sent = self._send_invite(page)
            if not invite_sent:
                # Check for error messages
                error_result = self._check_error_messages(page, email)
                if error_result:
                    return error_result
                return OperationResult.unknown_error(email, "Could not send invite")

            # Step 4: Check result
            result = self._check_invite_result(page, email)

            # Log result
            log_member_result(email, result.message or result.result.description, result.result.icon)

            return result

        except Exception as e:
            log_operation_error("Invite member", e, email)
            return OperationResult.unknown_error(email, str(e))

    def invite_members_batch(
        self,
        members: List[Member],
        stop_on_error: bool = False
    ) -> BatchOperationResult:
        """
        Invite multiple members in batch

        Args:
            members: List of Member objects to invite
            stop_on_error: Stop processing on first non-recoverable error

        Returns:
            BatchOperationResult with all results and summary
        """
        self._is_running = True
        self._stop_requested = False

        batch_result = BatchOperationResult(total=len(members))
        self._current_batch = batch_result

        log_operation_start("Batch invite", f"{len(members)} members")

        try:
            # Navigate to family page first
            if not self.navigate_to_family_page():
                batch_result.complete(stopped=True)
                return batch_result

            for i, member in enumerate(members):
                # Check for stop request
                if self._stop_requested:
                    logger.info("Batch operation stopped by user")
                    break

                # Skip already processed members
                if member.is_completed:
                    continue

                # Mark as processing
                member.mark_processing()

                # Progress callback
                if self._on_progress:
                    self._on_progress(i + 1, len(members))

                # Perform invite
                result = self.invite_member(member.email)
                batch_result.add_result(result)

                # Update member status based on result
                self._update_member_from_result(member, result)

                # Member result callback
                if self._on_member_result:
                    self._on_member_result(member, result)

                # Check for stop conditions
                if stop_on_error and result.result == InviteResult.BLOCKED:
                    logger.warning("Stopping due to blocked error")
                    break

                if result.result == InviteResult.NEED_MANUAL:
                    logger.warning("Stopping - manual intervention required")
                    break

                # Random delay between invites
                if i < len(members) - 1:  # Don't delay after last invite
                    self._random_delay()

            batch_result.complete(stopped=self._stop_requested)
            log_operation_success("Batch invite", batch_result.get_summary_text())

        except Exception as e:
            log_operation_error("Batch invite", e)
            batch_result.complete(stopped=True)

        finally:
            self._is_running = False
            self._current_batch = None

        return batch_result

    def stop(self) -> None:
        """Request stop of current batch operation"""
        if self._is_running:
            self._stop_requested = True
            logger.info("Stop requested")

    def _click_invite_button(self, page: ChromiumPage) -> bool:
        """Click the invite member button"""
        for selector in FamilyPageLocators.INVITE_BUTTON.all_selectors():
            try:
                button = page.ele(selector, timeout=3)
                if button:
                    button.click()
                    time.sleep(0.5)  # Wait for dialog
                    return True
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        # Try the "Invite family member" option if direct button not found
        for selector in FamilyPageLocators.INVITE_FAMILY_MEMBER.all_selectors():
            try:
                option = page.ele(selector, timeout=2)
                if option:
                    option.click()
                    time.sleep(0.5)
                    return True
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        return False

    def _enter_email(self, page: ChromiumPage, email: str) -> bool:
        """Enter email in the invite dialog"""
        # Wait for dialog
        for selector in FamilyPageLocators.INVITE_DIALOG.all_selectors():
            try:
                ele = page.ele(selector, timeout=3)
                if ele:
                    break
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        # Find and fill email input
        for selector in FamilyPageLocators.EMAIL_INPUT.all_selectors():
            try:
                input_field = page.ele(selector, timeout=2)
                if input_field:
                    input_field.clear()
                    input_field.input(email)
                    time.sleep(0.3)
                    return True
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        return False

    def _send_invite(self, page: ChromiumPage) -> bool:
        """Click send invite button"""
        # Try send button first
        for selector in FamilyPageLocators.SEND_INVITE_BUTTON.all_selectors():
            try:
                button = page.ele(selector, timeout=2)
                if button:
                    button.click()
                    time.sleep(1)  # Wait for response
                    return True
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        # Try confirm button
        for selector in FamilyPageLocators.CONFIRM_INVITE_BUTTON.all_selectors():
            try:
                button = page.ele(selector, timeout=2)
                if button:
                    button.click()
                    time.sleep(1)
                    return True
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        return False

    def _check_error_messages(self, page: ChromiumPage, email: str) -> Optional[OperationResult]:
        """Check for error messages on the page"""
        # Already member
        for selector in FamilyPageLocators.ALREADY_MEMBER_ERROR.all_selectors():
            try:
                ele = page.ele(selector, timeout=1)
                if ele:
                    return OperationResult.already_member(email)
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        # Already invited
        for selector in FamilyPageLocators.ALREADY_INVITED_ERROR.all_selectors():
            try:
                ele = page.ele(selector, timeout=1)
                if ele:
                    return OperationResult.already_invited(email)
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        # Invalid email
        for selector in FamilyPageLocators.INVALID_EMAIL_ERROR.all_selectors():
            try:
                ele = page.ele(selector, timeout=1)
                if ele:
                    return OperationResult.invalid_email(email)
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        # Rate limit
        for selector in FamilyPageLocators.RATE_LIMIT_ERROR.all_selectors():
            try:
                ele = page.ele(selector, timeout=1)
                if ele:
                    return OperationResult.blocked(email, "Rate limit exceeded")
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        # Limit reached
        for selector in FamilyPageLocators.LIMIT_REACHED_ERROR.all_selectors():
            try:
                ele = page.ele(selector, timeout=1)
                if ele:
                    return OperationResult.blocked(email, "Maximum family members reached")
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        return None

    def _check_invite_result(self, page: ChromiumPage, email: str) -> OperationResult:
        """Check the result of invite operation"""
        # Check for success message
        for selector in FamilyPageLocators.SUCCESS_MESSAGE.all_selectors():
            try:
                ele = page.ele(selector, timeout=3)
                if ele:
                    # Close dialog if still open
                    self._close_dialog(page)
                    return OperationResult.success(email)
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        # Check for error messages
        error_result = self._check_error_messages(page, email)
        if error_result:
            self._close_dialog(page)
            return error_result

        # If dialog closed without error, assume success
        dialog_visible = False
        for selector in FamilyPageLocators.INVITE_DIALOG.all_selectors():
            try:
                ele = page.ele(selector, timeout=1)
                if ele:
                    dialog_visible = True
                    break
            except ElementNotFoundError:
                continue
            except Exception:
                continue

        if not dialog_visible:
            return OperationResult.success(email)

        # Unknown state
        self._close_dialog(page)
        return OperationResult.unknown_error(email, "Could not determine result")

    def _close_dialog(self, page: ChromiumPage) -> None:
        """Close any open dialog"""
        for selector in FamilyPageLocators.CLOSE_DIALOG_BUTTON.all_selectors():
            try:
                button = page.ele(selector, timeout=1)
                if button:
                    button.click()
                    time.sleep(0.5)
                    return
            except ElementNotFoundError:
                continue
            except Exception:
                continue

    def _random_delay(self) -> None:
        """Add human-like random delay between operations"""
        if self._human_delay:
            # Use HumanDelay for more natural timing with Gaussian distribution
            delay = self._human_delay.wait_sync()
            logger.debug(f"Waiting {delay:.1f}s before next operation (human-like)")
        else:
            # Fallback to simple random delay
            min_delay = self.config.operation.min_delay
            max_delay = self.config.operation.max_delay
            delay = random.uniform(min_delay, max_delay)
            logger.debug(f"Waiting {delay:.1f}s before next operation")
            time.sleep(delay)

    def _update_member_from_result(self, member: Member, result: OperationResult) -> None:
        """Update member status based on operation result"""
        if result.result == InviteResult.SUCCESS:
            member.mark_success(result.message or "Invitation sent")
        elif result.result == InviteResult.ALREADY_MEMBER:
            member.mark_already_member()
        elif result.result == InviteResult.ALREADY_INVITED:
            member.mark_already_invited()
        elif result.result == InviteResult.INVALID_EMAIL:
            member.mark_invalid(result.message or "Invalid email")
        elif result.result == InviteResult.BLOCKED:
            member.mark_failed(result.message or "Blocked")
        elif result.result == InviteResult.NEED_MANUAL:
            member.mark_failed(result.message or "Manual intervention required")
        else:
            member.mark_failed(result.message or "Unknown error")

    def get_family_members(self) -> Optional[FamilyInfo]:
        """
        Get current family group members information

        Returns:
            FamilyInfo object containing members list and statistics,
            or None if unable to retrieve
        """
        page = self.browser.page
        if not page:
            logger.warning("Browser page not available for getting family members")
            return None

        log_operation_start("Get family members")

        try:
            # Navigate to family page if not already there
            current_url = page.url or ""
            if "family" not in current_url.lower():
                if not self.navigate_to_family_page():
                    return None

            # Wait for page to stabilize
            time.sleep(2)

            members: List[FamilyMember] = []

            # Try to find member elements using various strategies
            member_elements = self._find_member_elements(page)

            if member_elements:
                for elem in member_elements:
                    member = self._parse_member_element(page, elem)
                    if member:
                        members.append(member)

            # If no members found via elements, try text-based extraction
            if not members:
                members = self._extract_members_from_page_text(page)

            # Create FamilyInfo object
            family_info = FamilyInfo(
                members=members,
                max_members=6,
                owner_email=members[0].email if members and members[0].is_manager else None,
                updated_at=datetime.now()
            )

            log_operation_success("Get family members", f"Found {len(members)} members")
            return family_info

        except Exception as e:
            log_operation_error("Get family members", e)
            return None

    def _find_member_elements(self, page: ChromiumPage) -> List:
        """Find member list elements on the page"""
        elements = []

        # Try to find member cards/items on myaccount.google.com/family/details page
        # The page shows member cards with profile pictures and names
        selectors_to_try = [
            # Try role=listitem for member items
            '@role=listitem',
            # Try common class patterns
            '.member-item',
            # Try data attributes
            '@data-member-email',
            # Try aria labels
            '@aria-label:成员',
            '@aria-label:member',
        ]
        
        for selector in selectors_to_try:
            try:
                found = page.eles(selector, timeout=2)
                if found and len(found) > 0:
                    elements.extend(found)
                    logger.debug(f"Found {len(found)} elements with selector: {selector}")
                    break
            except ElementNotFoundError:
                continue
            except Exception as e:
                logger.debug(f"Error finding elements with {selector}: {e}")
                continue

        # Also try the original locators
        if not elements:
            for selector in FamilyPageLocators.MEMBER_ITEM.all_selectors():
                try:
                    found = page.eles(selector, timeout=2)
                    if found:
                        elements.extend(found)
                        break
                except ElementNotFoundError:
                    continue
                except Exception:
                    continue

        return elements

    def _parse_member_element(self, page: ChromiumPage, elem) -> Optional[FamilyMember]:
        """Parse a member element to extract member info"""
        try:
            email = None
            name = None
            role = "member"

            # Try to get email from data attribute
            email = elem.attr("data-member-email")

            # Try to find email in child elements or text
            if not email:
                text = elem.text or ""
                # Look for email pattern in text
                import re
                email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
                if email_match:
                    email = email_match.group()

            if not email:
                return None

            # Try to determine role
            elem_text = (elem.text or "").lower()
            if any(word in elem_text for word in ["manager", "管理员", "owner", "家长"]):
                role = "manager"

            # Try to get name
            name = elem.attr("data-member-name")

            return FamilyMember(
                email=email,
                role=role,
                name=name
            )

        except Exception as e:
            logger.debug(f"Failed to parse member element: {e}")
            return None

    def _extract_members_from_page_text(self, page: ChromiumPage) -> List[FamilyMember]:
        """Fallback: Extract member emails from page text using regex"""
        members = []

        try:
            # Get page text content
            page_text = page.html or ""

            # Find all email addresses
            import re
            email_pattern = r'[\w\.-]+@[\w\.-]+\.\w+'
            emails = list(dict.fromkeys(re.findall(email_pattern, page_text)))  # Preserve order, remove duplicates

            # Filter to likely member emails (exclude system/service emails)
            excluded_domains = {'gstatic.com', 'googleapis.com', 'googleusercontent.com'}
            excluded_prefixes = {'noreply', 'support', 'help', 'admin'}
            
            filtered_emails = []
            for email in emails:
                email_lower = email.lower()
                domain = email_lower.split('@')[-1]
                prefix = email_lower.split('@')[0]
                
                # Skip system emails
                if domain in excluded_domains:
                    continue
                if any(prefix.startswith(p) for p in excluded_prefixes):
                    continue
                    
                filtered_emails.append(email)

            # Create member objects
            for i, email in enumerate(filtered_emails[:6]):  # Max 6 members
                # First email found is usually the manager
                role = "manager" if i == 0 else "member"
                members.append(FamilyMember(email=email, role=role))
                
            logger.debug(f"Extracted {len(members)} members from page text: {[m.email for m in members]}")

        except Exception as e:
            logger.debug(f"Failed to extract members from page text: {e}")

        return members

    def get_member_count(self) -> int:
        """Quick method to get current member count"""
        family_info = self.get_family_members()
        return family_info.member_count if family_info else 0

    def get_slots_remaining(self) -> int:
        """Quick method to get remaining available slots"""
        family_info = self.get_family_members()
        return family_info.slots_remaining if family_info else 6

