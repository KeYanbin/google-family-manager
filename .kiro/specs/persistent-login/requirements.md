# Requirements Document

## Introduction

实现持久化登录功能，让用户登录一次后账号状态一直保持，就像使用普通 Chrome 浏览器一样。打开应用时自动恢复登录状态，无需重复登录。

## Glossary

- **Session_Manager**: 管理浏览器会话和 Profile 目录的模块
- **Browser_Profile**: 浏览器用户数据目录，包含 cookies、localStorage 等登录状态
- **Login_State**: 用户在 Google 的登录状态（已登录/未登录）
- **Session_Metadata**: 本地存储的会话元数据（创建时间、最后使用时间等）

## Requirements

### Requirement 1: 永久会话存储

**User Story:** As a user, I want my login session to persist indefinitely, so that I don't need to re-login every time I use the application.

#### Acceptance Criteria

1. THE Session_Manager SHALL store Browser_Profile data without automatic expiration
2. WHEN a user successfully logs in, THE Session_Manager SHALL save the Browser_Profile for future use
3. THE Session_Manager SHALL NOT delete or invalidate sessions based on local time limits
4. WHEN the application starts, THE Session_Manager SHALL preserve all existing Browser_Profile data

### Requirement 2: 自动会话恢复

**User Story:** As a user, I want the application to automatically restore my login state when I open it, so that I can immediately use my logged-in account.

#### Acceptance Criteria

1. WHEN the application starts with an existing Browser_Profile, THE Browser_Manager SHALL use that profile to restore the session
2. WHEN a Browser_Profile exists for an account, THE Session_Manager SHALL report the session as valid
3. THE Browser_Manager SHALL load the saved cookies and localStorage from the Browser_Profile automatically

### Requirement 3: 实际登录状态检测

**User Story:** As a user, I want the system to detect my actual login state from Google, so that I know when I truly need to re-login.

#### Acceptance Criteria

1. WHEN checking login validity, THE Session_Manager SHALL verify the actual Login_State by checking Google's response
2. IF Google requires re-authentication, THEN THE Session_Manager SHALL mark the session as needing re-login
3. WHEN the actual Login_State is valid, THE Session_Manager SHALL allow operations to proceed without re-login
4. THE Session_Manager SHALL NOT rely solely on local Session_Metadata expiration times

### Requirement 4: 会话元数据管理

**User Story:** As a user, I want to see when I last used each account, so that I can manage my accounts effectively.

#### Acceptance Criteria

1. THE Session_Manager SHALL track and display the last_used timestamp for each account
2. WHEN an account is used, THE Session_Manager SHALL update the last_used timestamp
3. THE Session_Manager SHALL allow users to manually delete sessions when desired
4. THE Session_Manager SHALL NOT automatically delete sessions based on age

### Requirement 5: 配置选项

**User Story:** As a user, I want to optionally configure session behavior, so that I can choose between persistent and time-limited sessions.

#### Acceptance Criteria

1. WHERE persistent_session is enabled (default), THE Session_Manager SHALL keep sessions indefinitely
2. WHERE persistent_session is disabled, THE Session_Manager SHALL use the configured max_age_hours for expiration
3. THE Config SHALL provide a persistent_session option with default value of True
