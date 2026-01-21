"""
Login Page Locators
Centralized selectors for Google login page elements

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


class LoginPageLocators:
    """
    Google Login Page Element Locators

    Organized by login flow stages:
    1. Email input
    2. Password input
    3. 2FA challenges
    4. Success indicators

    DrissionPage selector syntax used
    """

    # Page URLs
    LOGIN_URL = "https://accounts.google.com/signin"
    ACCOUNTS_URL = "https://accounts.google.com"
    MYACCOUNT_URL = "https://myaccount.google.com"

    # ===== Email Input Stage =====
    EMAIL_INPUT = Locator(
        primary='t:input@type=email',
        fallbacks=[
            '#identifierId',
            't:input@name=identifier',
            '@aria-label=Email or phone',
            '@aria-label=电子邮件地址或电话号码',
            '@aria-label=邮箱或电话号码',
        ],
        description="Email input field"
    )

    EMAIL_NEXT_BUTTON = Locator(
        primary='#identifierNext button',
        fallbacks=[
            'css:#identifierNext button',
            'x://div[@id="identifierNext"]//button',
            'x://button[.//text()="下一步"]',
            'x://button[contains(.,"Next")]',
        ],
        description="Next button after email"
    )

    # ===== Password Input Stage =====
    PASSWORD_INPUT = Locator(
        primary='t:input@type=password',
        fallbacks=[
            't:input@name=Passwd',
            't:input@name=password',
            '@aria-label=Enter your password',
            '@aria-label=输入您的密码',
            '@aria-label=输入密码',
        ],
        description="Password input field"
    )

    PASSWORD_NEXT_BUTTON = Locator(
        primary='#passwordNext button',
        fallbacks=[
            'css:#passwordNext button',
            'x://div[@id="passwordNext"]//button',
            'x://button[.//text()="下一步"]',
            'x://button[contains(.,"Next")]',
        ],
        description="Next button after password"
    )

    # ===== 2FA Challenge Stage =====
    TOTP_INPUT = Locator(
        primary='t:input@type=tel',
        fallbacks=[
            '#totpPin',
            't:input@name=totpPin',
            '@aria-label=Enter code',
            '@aria-label=输入验证码',
            '@aria-label=输入动态口令',
        ],
        description="TOTP/2FA code input"
    )

    TOTP_NEXT_BUTTON = Locator(
        primary='#totpNext button',
        fallbacks=[
            'css:#totpNext button',
            'x://div[@id="totpNext"]//button',
            'x://button[.//text()="下一步"]',
            'x://button[contains(.,"Next")]',
        ],
        description="Next button after 2FA code"
    )

    # ===== Challenge Detection =====
    CAPTCHA_FRAME = Locator(
        primary='t:iframe@src:recaptcha',
        fallbacks=[
            't:iframe@title:reCAPTCHA',
            '.g-recaptcha',
        ],
        description="reCAPTCHA challenge frame"
    )

    PHONE_VERIFICATION = Locator(
        primary='@data-challengetype=12',
        fallbacks=[
            "@text()=Verify it's you",
            '@text()=验证您的身份',
        ],
        description="Phone verification challenge"
    )

    DEVICE_PROMPT = Locator(
        primary='@data-challengetype=9',
        fallbacks=[
            '@text()=Check your phone',
            '@text()=检查您的手机',
            '@text()=Tap Yes on your phone',
        ],
        description="Device prompt verification"
    )

    SECURITY_KEY = Locator(
        primary='@data-challengetype=6',
        fallbacks=[
            '@text()=Use your Security Key',
            '@text()=使用安全密钥',
        ],
        description="Security key challenge"
    )

    # ===== Error Messages =====
    EMAIL_ERROR = Locator(
        primary='@aria-live=assertive',
        fallbacks=[
            '.o6cuMc',
            "@text()=Couldn't find your Google Account",
            '@text()=找不到您的 Google 账号',
        ],
        description="Email error message"
    )

    PASSWORD_ERROR = Locator(
        primary='@aria-live=assertive',
        fallbacks=[
            '.o6cuMc',
            '@text()=Wrong password',
            '@text()=密码错误',
        ],
        description="Password error message"
    )

    # ===== Success Indicators =====
    LOGGED_IN_AVATAR = Locator(
        primary='t:img@aria-label:Google Account',
        fallbacks=[
            't:a@aria-label:Google Account',
            '@data-ogsr-up',
            't:img@data-noaft',
        ],
        description="Logged-in user avatar"
    )

    MYACCOUNT_HEADER = Locator(
        primary='@text()=Manage your Google Account',
        fallbacks=[
            '@text()=管理您的 Google 账号',
            '@aria-label:Google Account',
        ],
        description="MyAccount page header"
    )

    # ===== Account Picker =====
    ACCOUNT_CHIP = Locator(
        primary='@data-identifier',
        fallbacks=[
            '@data-email',
            '.JDAKTe',
        ],
        description="Account selection chip"
    )

    ADD_ACCOUNT_BUTTON = Locator(
        primary='@text()=Use another account',
        fallbacks=[
            '@text()=使用其他账号',
            '@data-value=ADD_ACCOUNT',
        ],
        description="Add another account button"
    )

    @classmethod
    def get_challenge_locators(cls) -> List[Locator]:
        """Get all challenge detection locators"""
        return [
            cls.CAPTCHA_FRAME,
            cls.PHONE_VERIFICATION,
            cls.DEVICE_PROMPT,
            cls.SECURITY_KEY,
        ]

    @classmethod
    def detect_page_state(cls) -> dict:
        """
        Get locator patterns for detecting current page state

        Returns:
            Dict mapping state names to locator lists
        """
        return {
            "email_input": [cls.EMAIL_INPUT],
            "password_input": [cls.PASSWORD_INPUT],
            "totp_input": [cls.TOTP_INPUT],
            "captcha": [cls.CAPTCHA_FRAME],
            "phone_verify": [cls.PHONE_VERIFICATION],
            "device_prompt": [cls.DEVICE_PROMPT],
            "security_key": [cls.SECURITY_KEY],
            "logged_in": [cls.LOGGED_IN_AVATAR, cls.MYACCOUNT_HEADER],
            "account_picker": [cls.ACCOUNT_CHIP],
            "email_error": [cls.EMAIL_ERROR],
            "password_error": [cls.PASSWORD_ERROR],
        }
