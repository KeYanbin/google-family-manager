"""
Email Validation Module
Provides email format validation and parsing utilities for the UI layer.

This module implements Property 7 (Email Format Validation) and Property 8 (Email Import Parsing)
from the UI refactor design document.
"""

import re
from typing import List, Tuple


# Email validation pattern based on design requirements:
# - Contains exactly one '@'
# - Has non-empty local and domain parts
# - Domain contains at least one '.'
EMAIL_PATTERN = re.compile(
    r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
)


def validate_email(email: str) -> bool:
    """
    Validate if a string is a valid email format.
    
    A valid email must:
    - Contain exactly one '@' symbol
    - Have non-empty local part (before @)
    - Have non-empty domain part (after @)
    - Domain must contain at least one '.'
    
    Args:
        email: The string to validate
        
    Returns:
        True if the string is a valid email format, False otherwise
        
    Examples:
        >>> validate_email("user@example.com")
        True
        >>> validate_email("invalid-email")
        False
        >>> validate_email("")
        False
    """
    if not email or not isinstance(email, str):
        return False
    
    email = email.strip()
    if not email:
        return False
    
    return bool(EMAIL_PATTERN.match(email))


def parse_email_list(text: str) -> Tuple[List[str], List[str]]:
    """
    Parse a text containing email addresses and separate valid from invalid.
    
    Supports multiple formats:
    - One email per line
    - Comma-separated emails
    - Semicolon-separated emails
    - Mixed formats
    
    The function normalizes emails to lowercase and removes duplicates.
    
    Args:
        text: Text containing email addresses
        
    Returns:
        A tuple of (valid_emails, invalid_emails) where:
        - valid_emails: List of valid, normalized email addresses
        - invalid_emails: List of invalid email strings
        
    Note:
        The count of valid + invalid equals total non-empty lines/entries.
        
    Examples:
        >>> parse_email_list("user@example.com\\ninvalid\\ntest@test.org")
        (['user@example.com', 'test@test.org'], ['invalid'])
    """
    if not text or not isinstance(text, str):
        return ([], [])
    
    # Normalize separators: replace commas and semicolons with newlines
    normalized = text.replace(",", "\n").replace(";", "\n")
    
    valid_emails: List[str] = []
    invalid_emails: List[str] = []
    seen: set = set()
    
    for line in normalized.splitlines():
        entry = line.strip()
        
        # Skip empty lines
        if not entry:
            continue
        
        # Normalize to lowercase for deduplication
        normalized_entry = entry.lower()
        
        # Skip duplicates
        if normalized_entry in seen:
            continue
        
        seen.add(normalized_entry)
        
        if validate_email(entry):
            valid_emails.append(normalized_entry)
        else:
            invalid_emails.append(entry)
    
    return (valid_emails, invalid_emails)
