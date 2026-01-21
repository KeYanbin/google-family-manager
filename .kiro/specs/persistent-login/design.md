# Design Document: Persistent Login

## Overview

本设计实现持久化登录功能：**登录一次后永久保持，除非 Google 登录状态真的过期**。

核心思路非常简单：
1. **移除本地过期检查** - 完全信任浏览器 Profile 中的 cookies
2. **每个账号独立 Profile** - 已有实现，保持不变
3. **让 Google 决定** - 只有当 Google 要求重新认证时才需要重新登录

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Application                             │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐     │
│  │  Account 1  │───▶│  Profile 1  │───▶│  Browser 1  │     │
│  │  Account 2  │───▶│  Profile 2  │───▶│  Browser 2  │     │
│  │  Account N  │───▶│  Profile N  │───▶│  Browser N  │     │
│  └─────────────┘    └─────────────┘    └─────────────┘     │
│                            │                                │
│                            ▼                                │
│                     ┌─────────────────────────────┐        │
│                     │  Google Cookies (永久保存)   │        │
│                     │  由 Google 决定何时过期      │        │
│                     └─────────────────────────────┘        │
└─────────────────────────────────────────────────────────────┘
```

**关键点**：每个账号有独立的浏览器 Profile，登录状态由 Google 的 cookies 决定，不是本地时间。

## Components and Interfaces

### 1. SessionManager 修改（核心改动）

只需修改 `has_valid_session()` 方法，移除过期检查：

```python
class SessionManager:
    def has_valid_session(self, email: str) -> bool:
        """
        检查会话是否有效
        
        简化逻辑：只检查 Profile 目录是否存在
        不再检查本地过期时间，让 Google 的 cookies 决定
        """
        session_info = self.get_session_info(email)
        if session_info is None:
            return False
            
        profile_path = self._get_profile_path(email)
        if not profile_path.exists():
            return False
        
        # 只检查 is_valid 标记（用于手动登出）
        # 不再检查 is_expired
        return session_info.is_valid
    
    def cleanup_expired(self) -> int:
        """
        清理会话 - 不再自动清理
        
        只清理被标记为 is_valid=False 的会话
        """
        removed = 0
        for session_info in self.list_sessions():
            if not session_info.is_valid:
                if self.delete_session(session_info.email):
                    removed += 1
        return removed
```

### 2. SessionInfo 简化

`is_expired` 属性保留但不再用于判断会话有效性：

```python
@dataclass
class SessionInfo:
    # ... 现有字段保持不变 ...
    
    @property
    def is_expired(self) -> bool:
        """仅用于显示信息，不影响会话有效性判断"""
        return datetime.now() > self.expires_at
```

### 3. 无需修改的部分

- `BrowserManager` - 已经正确使用 `user_data_path`
- `CredentialsManager` - 凭证管理独立于会话
- `Config` - 可选添加配置项，但默认行为就是持久化

## Data Models

### Session Metadata (session_meta.json)

保持现有结构不变：

```json
{
    "email": "user@gmail.com",
    "created_at": "2024-01-15T10:30:00",
    "last_used": "2024-01-20T15:45:00",
    "expires_at": "2024-01-21T10:30:00",
    "profile_path": "/path/to/profile",
    "is_valid": true
}
```

字段说明：
- `expires_at`: 保留但不再用于判断有效性
- `is_valid`: 用于手动标记会话无效（如用户主动删除账号）
- `last_used`: 记录最后使用时间，方便用户管理
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do.*

### Property 1: Profile existence determines session validity

*For any* email with an existing profile directory and is_valid=True in metadata, has_valid_session() SHALL return True regardless of the expires_at timestamp.

**Validates: Requirements 1.1, 1.3, 2.2**

### Property 2: Session save creates profile directory

*For any* email, after calling save_session_metadata(), the profile directory for that email SHALL exist.

**Validates: Requirements 1.2**

### Property 3: Manual deletion removes session completely

*For any* email with an existing session, after calling delete_session(), has_valid_session() SHALL return False and the profile directory SHALL not exist.

**Validates: Requirements 4.3**

### Property 4: Cleanup only removes invalid sessions

*For any* set of sessions, calling cleanup_expired() SHALL only remove sessions where is_valid=False, regardless of their expires_at values.

**Validates: Requirements 1.3, 4.4**

### Property 5: Last used timestamp updates correctly

*For any* session, after calling update_last_used(), the last_used timestamp in the metadata SHALL be updated to the current time.

**Validates: Requirements 4.1, 4.2**

## Error Handling

| Scenario | Handling |
|----------|----------|
| Profile directory missing | Return session invalid, prompt re-login |
| Metadata file corrupted | Attempt to recover, or mark invalid |
| Google requires re-auth | 用户在浏览器中看到登录页面，正常登录即可 |

## Testing Strategy

### Unit Tests

- Test `has_valid_session()` returns True when profile exists (regardless of expires_at)
- Test `has_valid_session()` returns False when profile missing
- Test `cleanup_expired()` only removes is_valid=False sessions
- Test `delete_session()` removes profile directory

### Property-Based Tests

使用 `hypothesis` 库：

1. **Property 1 Test**: 生成随机过期时间戳，验证只要 profile 存在就返回 True
2. **Property 4 Test**: 生成多个会话，验证 cleanup 只删除 is_valid=False 的
