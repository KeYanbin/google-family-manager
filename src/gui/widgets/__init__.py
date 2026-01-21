# GUI Widgets Package
"""Custom widget components"""

from .progress_bar import CustomProgressBar
from .progress_display import ProgressDisplay, ProgressState
from .email_list import EmailListWidget
from .account_selector import AccountSelectorSection
from .account_list_popup import AccountListPopup, AccountItemWidget
from .add_account_dialog import AddAccountDialog
from .confirm_dialog import ConfirmDialog, DeleteAccountDialog, SwitchConfirmDialog
from .account_card import AccountCard
from .pagination import Pagination
from .account_list_panel import AccountListPanel
from .error_state import ErrorState, ErrorDialog, ErrorSeverity

__all__ = [
    "CustomProgressBar",
    "ProgressDisplay",
    "ProgressState",
    "EmailListWidget",
    "AccountSelectorSection",
    "AccountListPopup",
    "AccountItemWidget",
    "AddAccountDialog",
    "ConfirmDialog",
    "DeleteAccountDialog",
    "SwitchConfirmDialog",
    "AccountCard",
    "Pagination",
    "AccountListPanel",
    "ErrorState",
    "ErrorDialog",
    "ErrorSeverity",
]
