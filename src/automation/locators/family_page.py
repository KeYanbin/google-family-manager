"""
Family Page Locators
Centralized selectors for Google Family Group page elements

DrissionPage 定位器语法：
- CSS: 直接使用 CSS 选择器
- Text: @text=xxx 或 @text()xxx (包含)
- XPATH: x://div
- ID: #id
- Class: .class
- Attribute: @attr=value
"""

from dataclasses import dataclass
from typing import List


@dataclass
class Locator:
    """
    Represents a page element locator with fallbacks

    Attributes:
        primary: Primary selector (DrissionPage format)
        fallbacks: Alternative selectors if primary fails
        description: Human-readable description
    """
    primary: str
    fallbacks: List[str]
    description: str

    def all_selectors(self) -> List[str]:
        """Get all selectors including primary and fallbacks"""
        return [self.primary] + self.fallbacks


class FamilyPageLocators:
    """
    Google Family Group Page Element Locators

    Target URL: https://families.google.com/families
    DrissionPage selector syntax used
    """

    # Page URLs
    FAMILY_URL = "https://myaccount.google.com/family/details"
    FAMILY_MEMBERS_URL = "https://myaccount.google.com/family/details"
    FAMILY_URL_ALT = "https://families.google.com/families"

    # ===== Navigation =====
    FAMILY_MENU = Locator(
        primary='@aria-label=Family group settings',
        fallbacks=[
            '@aria-label=家庭组设置',
            '@data-mat-icon-name=settings',
            '@text()=Settings',
        ],
        description="Family settings menu"
    )

    MEMBERS_TAB = Locator(
        primary='@text()=Family members',
        fallbacks=[
            '@text()=家庭成员',
            '@aria-label:members',
            't:a@href:members',
        ],
        description="Family members tab"
    )

    # ===== Invite Member =====
    INVITE_BUTTON = Locator(
        primary='@text()=Invite',
        fallbacks=[
            '@text()=邀请',
            '@text()=Add',
            '@text()=添加',
            '@aria-label:Invite',
            '@aria-label:邀请',
        ],
        description="Invite member button"
    )

    INVITE_FAMILY_MEMBER = Locator(
        primary='@text()=Invite family member',
        fallbacks=[
            '@text()=邀请家庭成员',
            '@text()=Add family member',
            '@text()=添加家庭成员',
        ],
        description="Invite family member option"
    )

    EMAIL_INPUT = Locator(
        primary='t:input@type=email',
        fallbacks=[
            't:input@aria-label:Email',
            't:input@aria-label:邮箱',
            't:input@placeholder:email',
            't:input@placeholder:邮箱',
        ],
        description="Email input for invitation"
    )

    SEND_INVITE_BUTTON = Locator(
        primary='@text()=Send',
        fallbacks=[
            '@text()=发送',
            '@text()=Invite',
            '@text()=邀请',
            '@aria-label:Send invite',
            't:button@type=submit',
        ],
        description="Send invitation button"
    )

    CONFIRM_INVITE_BUTTON = Locator(
        primary='@text()=Send invite',
        fallbacks=[
            '@text()=发送邀请',
            '@text()=Confirm',
            '@text()=确认',
        ],
        description="Confirm invitation button"
    )

    # ===== Member List =====
    MEMBER_LIST_CONTAINER = Locator(
        primary='@aria-label=Family members',
        fallbacks=[
            '@aria-label=家庭成员',
            '@role=list',
            '.family-members-list',
            '@data-testid=members-list',
        ],
        description="Container for member list"
    )

    MEMBER_ITEM = Locator(
        primary='@data-member-email',
        fallbacks=[
            '.member-item',
            '@role=listitem',
            '@data-testid=member-item',
        ],
        description="Member list item"
    )

    MEMBER_EMAIL = Locator(
        primary='@data-member-email',
        fallbacks=[
            '.member-email',
            '@aria-label:@',
            '@data-testid=member-email',
        ],
        description="Member email display"
    )

    MEMBER_NAME = Locator(
        primary='@data-member-name',
        fallbacks=[
            '.member-name',
            '@data-testid=member-name',
        ],
        description="Member display name"
    )

    MEMBER_ROLE = Locator(
        primary='@text()=Manager',
        fallbacks=[
            '@text()=管理员',
            '@text()=Owner',
            '@text()=家长',
            '@text()=Member',
            '@text()=成员',
        ],
        description="Member role badge"
    )

    MEMBER_AVATAR = Locator(
        primary='@aria-label:profile',
        fallbacks=[
            '@aria-label=头像',
            'img.member-avatar',
            '@data-testid=member-avatar',
        ],
        description="Member avatar image"
    )

    PENDING_INVITE_BADGE = Locator(
        primary='@text()=Pending',
        fallbacks=[
            '@text()=待处理',
            '@text()=Invited',
            '@text()=已邀请',
            '.pending-badge',
        ],
        description="Pending invitation badge"
    )

    # ===== Success/Error Messages =====
    SUCCESS_MESSAGE = Locator(
        primary='@text()=Invitation sent',
        fallbacks=[
            '@text()=邀请已发送',
            '@text()=Successfully',
            '@text()=成功',
        ],
        description="Invitation success message"
    )

    ALREADY_MEMBER_ERROR = Locator(
        primary='@text()=already a member',
        fallbacks=[
            '@text()=已是成员',
            '@text()=already in',
            '@text()=已在家庭组中',
        ],
        description="Already member error"
    )

    ALREADY_INVITED_ERROR = Locator(
        primary='@text()=already been invited',
        fallbacks=[
            '@text()=已邀请',
            '@text()=pending invitation',
            '@text()=已有待处理的邀请',
        ],
        description="Already invited error"
    )

    INVALID_EMAIL_ERROR = Locator(
        primary='@text()=valid email',
        fallbacks=[
            '@text()=有效的邮箱',
            '@text()=Invalid email',
            '@text()=邮箱格式无效',
            '@aria-invalid=true',
        ],
        description="Invalid email error"
    )

    LIMIT_REACHED_ERROR = Locator(
        primary='@text()=maximum number',
        fallbacks=[
            '@text()=达到上限',
            '@text()=limit reached',
            '@text()=已达最大成员数',
        ],
        description="Member limit reached error"
    )

    RATE_LIMIT_ERROR = Locator(
        primary='@text()=too many',
        fallbacks=[
            '@text()=过于频繁',
            '@text()=try again later',
            '@text()=请稍后再试',
        ],
        description="Rate limit error"
    )

    # ===== Dialog/Modal =====
    INVITE_DIALOG = Locator(
        primary='@role=dialog',
        fallbacks=[
            '.modal',
            '.dialog',
            '@aria-modal=true',
        ],
        description="Invitation dialog"
    )

    CLOSE_DIALOG_BUTTON = Locator(
        primary='@aria-label=Close',
        fallbacks=[
            '@aria-label=关闭',
            '@text()=Cancel',
            '@text()=取消',
        ],
        description="Close dialog button"
    )

    # ===== Page State Detection =====
    PAGE_LOADED = Locator(
        primary='@text()=Your family group',
        fallbacks=[
            '@text()=您的家庭组',
            '@text()=Family group',
            '@text()=家庭组',
            '@data-family-id',
        ],
        description="Family page loaded indicator"
    )

    NO_FAMILY_MESSAGE = Locator(
        primary='@text()=Create a family group',
        fallbacks=[
            '@text()=创建家庭组',
            '@text()=Start a family group',
            '@text()=开始使用家庭组',
        ],
        description="No family group message"
    )

    LOGIN_REQUIRED = Locator(
        primary='@text()=Sign in',
        fallbacks=[
            '@text()=登录',
            't:input@type=email',
        ],
        description="Login required indicator"
    )

    @classmethod
    def get_error_locators(cls) -> List[Locator]:
        """Get all error message locators"""
        return [
            cls.ALREADY_MEMBER_ERROR,
            cls.ALREADY_INVITED_ERROR,
            cls.INVALID_EMAIL_ERROR,
            cls.LIMIT_REACHED_ERROR,
            cls.RATE_LIMIT_ERROR,
        ]

    @classmethod
    def get_success_locators(cls) -> List[Locator]:
        """Get all success message locators"""
        return [
            cls.SUCCESS_MESSAGE,
        ]

    @classmethod
    def detect_page_state(cls) -> dict:
        """
        Get locator patterns for detecting current page state

        Returns:
            Dict mapping state names to locator lists
        """
        return {
            "page_loaded": [cls.PAGE_LOADED],
            "no_family": [cls.NO_FAMILY_MESSAGE],
            "login_required": [cls.LOGIN_REQUIRED],
            "invite_dialog": [cls.INVITE_DIALOG],
        }
