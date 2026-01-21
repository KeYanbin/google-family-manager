# Implementation Plan: Persistent Login

## Overview

实现持久化登录功能，让登录状态永久保持。改动非常小，只需修改 `SessionManager` 中的两个方法。

## Tasks

- [ ] 1. 修改 SessionManager.has_valid_session() 方法
  - 移除 `is_expired` 检查
  - 只检查 profile 目录存在和 `is_valid` 标记
  - _Requirements: 1.1, 1.3, 2.2_

- [ ] 2. 修改 SessionManager.cleanup_expired() 方法
  - 只清理 `is_valid=False` 的会话
  - 不再基于 `expires_at` 自动清理
  - _Requirements: 1.3, 4.4_

- [ ] 3. 更新单元测试
  - [ ] 3.1 测试 has_valid_session() 在 profile 存在时返回 True（无论 expires_at）
    - _Requirements: 1.1, 2.2_
  - [ ] 3.2 测试 cleanup_expired() 只删除 is_valid=False 的会话
    - _Requirements: 1.3, 4.4_

- [ ]* 4. 属性测试（可选）
  - [ ]* 4.1 Property 1: Profile existence determines session validity
    - **Property 1: Profile existence determines session validity**
    - **Validates: Requirements 1.1, 1.3, 2.2**
  - [ ]* 4.2 Property 4: Cleanup only removes invalid sessions
    - **Property 4: Cleanup only removes invalid sessions**
    - **Validates: Requirements 1.3, 4.4**

- [ ] 5. Checkpoint - 验证功能
  - 确保所有测试通过
  - 手动测试：登录账号，关闭应用，重新打开，验证登录状态保持

## Notes

- 改动非常小，只涉及 `src/automation/session.py` 文件
- 不需要修改配置文件或其他模块
- 向后兼容：现有的 session metadata 格式不变
