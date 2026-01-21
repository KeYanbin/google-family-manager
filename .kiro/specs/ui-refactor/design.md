# Design Document: UI Refactor

## Overview

本设计文档描述 Google Family Manager 应用程序 UI 重构的技术方案。重构基于 CustomTkinter 框架，采用组件化架构，实现更清晰的布局结构、统一的主题系统和更好的状态管理。

## Architecture

### 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                         App (CTk)                           │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                    MainWindow                          │  │
│  │  ┌─────────────────────────────────────────────────┐  │  │
│  │  │  HeaderBar (状态栏 + 标题)                       │  │  │
│  │  ├─────────────────────────────────────────────────┤  │  │
│  │  │  ContentArea (主内容区)                          │  │  │
│  │  │  ┌──────────────┬────────────────────────────┐  │  │  │
│  │  │  │ LoginPanel   │  OperationPanel            │  │  │  │
│  │  │  │ (账号管理)    │  (成员操作 + 进度)          │  │  │  │
│  │  │  └──────────────┴────────────────────────────┘  │  │  │
│  │  ├─────────────────────────────────────────────────┤  │  │
│  │  │  LogPanel (日志区域)                             │  │  │
│  │  └─────────────────────────────────────────────────┘  │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 组件层次结构

```
App
├── MainWindow
│   ├── HeaderBar
│   │   ├── AppTitle
│   │   └── StatusIndicator
│   ├── ContentArea
│   │   ├── LoginPanel (可折叠)
│   │   │   ├── AccountListPanel
│   │   │   │   ├── AccountCard[]
│   │   │   │   └── Pagination
│   │   │   └── LoginForm
│   │   └── OperationPanel
│   │       ├── EmailInputArea
│   │       ├── OperationControls
│   │       └── ProgressSection
│   └── LogPanel
│       ├── LogHeader (过滤 + 搜索)
│       └── LogDisplay
└── Theme (全局样式)
```

## Components and Interfaces

### 1. Theme System (主题系统)

```python
# theme.py - 集中式主题配置

class ThemeConfig:
    """主题配置类"""
    
    # 颜色定义
    colors: Dict[str, str] = {
        "primary": "#4285F4",
        "primary_hover": "#3367D6",
        "primary_light": "#E8F0FE",
        "success": "#34A853",
        "warning": "#FBBC05",
        "error": "#EA4335",
        "surface": "#FFFFFF",
        "surface_secondary": "#F8F9FA",
        "text_primary": "#202124",
        "text_secondary": "#5F6368",
        "border": "#DADCE0",
    }
    
    # 字体定义
    fonts: Dict[str, Tuple[str, int, str]] = {
        "heading_large": ("Segoe UI", 24, "bold"),
        "heading_medium": ("Segoe UI", 18, "bold"),
        "heading_small": ("Segoe UI", 14, "bold"),
        "body": ("Segoe UI", 13, "normal"),
        "body_small": ("Segoe UI", 11, "normal"),
        "monospace": ("Consolas", 12, "normal"),
    }
    
    # 间距定义
    spacing: Dict[str, int] = {
        "xs": 4, "sm": 8, "md": 16, "lg": 24, "xl": 32
    }
    
    # 圆角定义
    corner_radius: Dict[str, int] = {
        "button": 20, "button_small": 12, "entry": 10, "frame": 12, "card": 16
    }

def create_button(parent, variant: str = "primary", **kwargs) -> ctk.CTkButton:
    """工厂函数：创建样式化按钮"""
    
def create_entry(parent, **kwargs) -> ctk.CTkEntry:
    """工厂函数：创建样式化输入框"""
    
def create_frame(parent, variant: str = "default", **kwargs) -> ctk.CTkFrame:
    """工厂函数：创建样式化框架"""
```

### 2. MainWindow (主窗口)

```python
class MainWindow(ctk.CTkFrame):
    """主窗口组件"""
    
    def __init__(self, parent, config: Config):
        self.config = config
        self._state = AppState()
        
    # 状态管理
    def update_connection_status(self, connected: bool, email: str = None): ...
    def update_progress(self, current: int, total: int): ...
    def reset_progress(self): ...
    
    # 子组件访问
    @property
    def login_panel(self) -> LoginPanel: ...
    @property
    def operation_panel(self) -> OperationPanel: ...
    @property
    def log_panel(self) -> LogPanel: ...
```

### 3. LoginPanel (登录面板)

```python
class LoginPanel(ctk.CTkFrame):
    """登录和账号管理面板"""
    
    def __init__(
        self,
        parent,
        on_login_success: Callable[[str], None],
        on_logout: Callable[[], None]
    ):
        self._is_expanded = True
        self._is_logged_in = False
        
    # 公共接口
    def toggle_expand(self): ...
    def set_enabled(self, enabled: bool): ...
    def get_current_email(self) -> Optional[str]: ...
    def is_logged_in(self) -> bool: ...
    
    # 事件回调
    def _on_account_select(self, email: str): ...
    def _on_login_click(self): ...
    def _on_logout_click(self): ...
```

### 4. OperationPanel (操作面板)

```python
class OperationPanel(ctk.CTkFrame):
    """成员操作面板"""
    
    def __init__(
        self,
        parent,
        on_start: Callable[[], None],
        on_stop: Callable[[], None]
    ):
        self._is_running = False
        self._members: List[Member] = []
        
    # 公共接口
    def set_enabled(self, enabled: bool): ...
    def get_email_list(self) -> List[str]: ...
    def update_progress(self, current: int, total: int): ...
    def reset(self): ...
    
    # 邮箱验证
    def validate_emails(self) -> Tuple[List[str], List[str]]: ...
```

### 5. LogPanel (日志面板)

```python
class LogPanel(ctk.CTkFrame):
    """日志显示面板"""
    
    # 日志级别
    class LogLevel(Enum):
        INFO = "info"
        SUCCESS = "success"
        WARNING = "warning"
        ERROR = "error"
    
    def __init__(self, parent, max_lines: int = 1000):
        self._auto_scroll = True
        self._filter_level: Optional[LogLevel] = None
        self._search_text: str = ""
        
    # 公共接口
    def add_log(self, message: str, level: LogLevel = LogLevel.INFO): ...
    def clear(self): ...
    def set_filter(self, level: Optional[LogLevel]): ...
    def search(self, text: str): ...
    def export_logs(self, filepath: str): ...
```

### 6. AccountCard (账号卡片)

```python
class AccountCard(ctk.CTkFrame):
    """账号信息卡片"""
    
    def __init__(
        self,
        parent,
        account: Account,
        is_current: bool = False,
        on_select: Callable[[str], None] = None,
        on_delete: Callable[[str], None] = None,
        on_refresh: Callable[[str], None] = None
    ):
        self._is_expanded = False
        
    # 公共接口
    def set_current(self, is_current: bool): ...
    def expand(self): ...
    def collapse(self): ...
    def update_account(self, account: Account): ...
```

## Data Models

### AppState (应用状态)

```python
@dataclass
class AppState:
    """应用程序状态"""
    is_connected: bool = False
    current_email: Optional[str] = None
    is_operation_running: bool = False
    operation_progress: Tuple[int, int] = (0, 0)  # (current, total)
```

### UIConfig (UI配置)

```python
@dataclass
class UIConfig:
    """UI 配置"""
    theme: str = "light"  # light, dark, system
    scaling: float = 1.0
    window_width: int = 900
    window_height: int = 700
    min_width: int = 600
    min_height: int = 500
```

### LogEntry (日志条目)

```python
@dataclass
class LogEntry:
    """日志条目"""
    timestamp: datetime
    level: LogLevel
    message: str
    
    @property
    def formatted(self) -> str:
        return f"[{self.timestamp.strftime('%H:%M:%S')}] {self.message}"
```



## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Layout Structure Integrity

*For any* MainWindow instance, all required child components (HeaderBar, LoginPanel, OperationPanel, LogPanel) SHALL exist in the widget hierarchy and be properly nested.

**Validates: Requirements 1.1**

### Property 2: Responsive Layout Proportions

*For any* window resize operation within valid bounds (min_width to max_width, min_height to max_height), the ratio between section heights SHALL remain within acceptable tolerance (±10% of target ratio).

**Validates: Requirements 1.2, 7.1, 7.2, 7.4**

### Property 3: Theme Style Consistency

*For any* component created via theme factory functions (create_button, create_entry, create_frame), the resulting widget's style properties SHALL match the corresponding theme configuration values.

**Validates: Requirements 1.3, 5.2, 8.1, 8.2**

### Property 4: Account Selection State Update

*For any* account selection event, the LoginPanel SHALL update its internal state to reflect the selected account, and the UI SHALL display the selected account's credentials in the form fields.

**Validates: Requirements 2.2**

### Property 5: Login State Propagation

*For any* login or logout event, all dependent components (OperationPanel, status indicators) SHALL receive and reflect the updated connection state within one event loop cycle.

**Validates: Requirements 2.3, 9.3**

### Property 6: Panel Collapse Toggle

*For any* LoginPanel instance, calling toggle_expand() SHALL alternate the panel between expanded and collapsed states, and the visual representation SHALL match the internal state.

**Validates: Requirements 2.4**

### Property 7: Email Format Validation

*For any* string input, the email validation function SHALL return true if and only if the string matches a valid email format (contains exactly one '@', has non-empty local and domain parts, domain contains at least one '.').

**Validates: Requirements 2.5, 3.5**

### Property 8: Email Import Parsing

*For any* text file containing email addresses (one per line), the import function SHALL extract all valid email addresses and report invalid lines, with the count of valid + invalid equaling total non-empty lines.

**Validates: Requirements 3.2**

### Property 9: Operation Control States

*For any* operation state (idle, running, completed), the operation control buttons SHALL have the correct enabled/disabled states: start enabled only when idle with valid emails, stop enabled only when running.

**Validates: Requirements 3.3**

### Property 10: Log Color Coding

*For any* log entry added with a specific level (INFO, SUCCESS, WARNING, ERROR), the displayed text SHALL use the color defined in the theme for that level.

**Validates: Requirements 4.1**

### Property 11: Log Auto-Scroll Behavior

*For any* sequence of log additions when auto-scroll is enabled, the scroll position SHALL be at the bottom (showing the latest entry) after each addition.

**Validates: Requirements 4.2**

### Property 12: Log Level Filtering

*For any* filter level setting, the visible log entries SHALL include only entries with matching or higher severity levels, and the count of visible entries SHALL be less than or equal to total entries.

**Validates: Requirements 4.3**

### Property 13: Log Search Functionality

*For any* non-empty search string, the search results SHALL include all and only log entries whose message contains the search string (case-insensitive).

**Validates: Requirements 4.4**

### Property 14: Log Rotation

*For any* sequence of log additions, the total number of stored log entries SHALL never exceed MAX_LINES, and when trimming occurs, the oldest entries SHALL be removed first.

**Validates: Requirements 4.5**

### Property 15: Progress Display Accuracy

*For any* progress update (current, total) where total > 0, the displayed percentage SHALL equal floor(current/total * 100), and the displayed counts SHALL match the input values exactly.

**Validates: Requirements 3.4, 6.1, 6.3**

### Property 16: Color Contrast Accessibility

*For any* text color and background color pair defined in the theme, the contrast ratio SHALL be at least 4.5:1 for normal text and 3:1 for large text, per WCAG 2.1 AA guidelines.

**Validates: Requirements 5.5, 10.2**

### Property 17: Keyboard Navigation

*For any* MainWindow instance, pressing Tab SHALL cycle focus through all major interactive sections in a logical order, and Shift+Tab SHALL cycle in reverse order.

**Validates: Requirements 10.1**

### Property 18: Minimum Window Size Enforcement

*For any* attempt to resize the window below minimum dimensions, the actual window size SHALL remain at or above the minimum (min_width × min_height).

**Validates: Requirements 7.3**

### Property 19: Error State Handling

*For any* error condition during operation (network error, validation error, etc.), the UI SHALL display an appropriate error message and remain in a usable state (not crash or freeze).

**Validates: Requirements 9.4**

## Error Handling

### 错误类型和处理策略

| 错误类型 | 处理策略 | 用户反馈 |
|---------|---------|---------|
| 网络连接失败 | 重试机制 + 超时 | 状态栏显示错误，日志记录详情 |
| 登录失败 | 显示错误原因 | 状态消息显示具体原因 |
| 邮箱格式无效 | 阻止操作开始 | 高亮无效邮箱，显示验证错误 |
| 文件导入失败 | 显示解析错误 | 对话框显示失败原因 |
| 操作中断 | 保存进度状态 | 显示已完成/未完成数量 |
| 组件渲染失败 | 降级显示 | 显示占位符，记录错误日志 |

### 错误状态 UI 表示

```python
class ErrorState:
    """错误状态管理"""
    
    @staticmethod
    def show_inline_error(widget: ctk.CTkWidget, message: str):
        """在组件旁显示内联错误"""
        
    @staticmethod
    def show_toast_error(parent: ctk.CTkWidget, message: str, duration: int = 3000):
        """显示临时错误提示"""
        
    @staticmethod
    def show_dialog_error(parent: ctk.CTkWidget, title: str, message: str):
        """显示错误对话框"""
```

## Testing Strategy

### 测试框架

- **单元测试**: pytest + pytest-mock
- **属性测试**: hypothesis (Python PBT 库)
- **UI 测试**: pytest + CustomTkinter 测试工具

### 测试类型

#### 单元测试
- 主题配置验证
- 邮箱格式验证函数
- 日志过滤和搜索逻辑
- 进度计算函数

#### 属性测试
- 每个正确性属性对应一个属性测试
- 最少 100 次迭代
- 使用 hypothesis 生成随机输入

#### 集成测试
- 组件间状态传递
- 登录/登出流程
- 批量操作流程

### 测试配置

```python
# conftest.py
import pytest
from hypothesis import settings

# 属性测试配置
settings.register_profile("ci", max_examples=100)
settings.register_profile("dev", max_examples=50)
settings.load_profile("ci")

@pytest.fixture
def mock_ctk_root():
    """创建模拟的 CTk 根窗口"""
    import customtkinter as ctk
    root = ctk.CTk()
    yield root
    root.destroy()
```

### 测试标注格式

每个属性测试必须包含以下注释：

```python
# Feature: ui-refactor, Property 7: Email Format Validation
# Validates: Requirements 2.5, 3.5
@given(st.text())
def test_email_validation_property(email_string):
    """For any string, validation returns true iff valid email format"""
    ...
```
