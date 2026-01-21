# Implementation Plan: UI Refactor

## Overview

本实现计划将 UI 重构分解为可执行的编码任务。采用增量开发方式，从主题系统开始，逐步重构各个组件，最后进行集成和测试。

## Tasks

- [x] 1. 重构主题系统
  - [x] 1.1 创建 ThemeConfig 类，集中定义颜色、字体、间距、圆角配置
    - 将现有 theme.py 中的常量重构为类属性
    - 添加类型注解
    - _Requirements: 5.1, 5.2_
  - [x] 1.2 实现组件工厂函数 (create_button, create_entry, create_frame, create_label)
    - 每个函数接受 variant 参数和额外 kwargs
    - 返回正确样式化的 CTk 组件
    - _Requirements: 8.1, 8.2_
  - [ ]* 1.3 编写主题样式一致性属性测试
    - **Property 3: Theme Style Consistency**
    - **Validates: Requirements 1.3, 5.2, 8.1, 8.2**
  - [ ]* 1.4 编写颜色对比度属性测试
    - **Property 16: Color Contrast Accessibility**
    - **Validates: Requirements 5.5, 10.2**

- [x] 2. 重构 LogPanel 组件
  - [x] 2.1 实现 LogEntry 数据类和 LogLevel 枚举
    - 定义日志条目结构
    - 实现格式化方法
    - _Requirements: 4.1_
  - [x] 2.2 重构 LogPanel，添加过滤和搜索功能
    - 添加过滤下拉菜单
    - 添加搜索输入框
    - 实现过滤和搜索逻辑
    - _Requirements: 4.3, 4.4_
  - [x] 2.3 实现日志轮转逻辑
    - 当超过 MAX_LINES 时自动删除最旧条目
    - _Requirements: 4.5_
  - [ ]* 2.4 编写日志颜色编码属性测试
    - **Property 10: Log Color Coding**
    - **Validates: Requirements 4.1**
  - [ ]* 2.5 编写日志过滤属性测试
    - **Property 12: Log Level Filtering**
    - **Validates: Requirements 4.3**
  - [ ]* 2.6 编写日志搜索属性测试
    - **Property 13: Log Search Functionality**
    - **Validates: Requirements 4.4**
  - [ ]* 2.7 编写日志轮转属性测试
    - **Property 14: Log Rotation**
    - **Validates: Requirements 4.5**

- [x] 3. Checkpoint - 确保主题和日志组件测试通过
  - 运行所有测试，确保通过
  - 如有问题，询问用户

- [-] 4. 实现邮箱验证模块
  - [x] 4.1 创建 email_validator.py 模块
    - 实现 validate_email(email: str) -> bool 函数
    - 实现 parse_email_list(text: str) -> Tuple[List[str], List[str]] 函数
    - _Requirements: 2.5, 3.5_
  - [ ]* 4.2 编写邮箱格式验证属性测试
    - **Property 7: Email Format Validation**
    - **Validates: Requirements 2.5, 3.5**
  - [ ]* 4.3 编写邮箱导入解析属性测试
    - **Property 8: Email Import Parsing**
    - **Validates: Requirements 3.2**

- [x] 5. 重构 LoginPanel 组件
  - [x] 5.1 重构 LoginPanel 布局，使用新主题工厂函数
    - 替换直接样式配置为工厂函数调用
    - 优化组件间距
    - _Requirements: 2.1, 2.2_
  - [x] 5.2 实现折叠/展开功能优化
    - 添加动画过渡（可选）
    - 确保状态正确切换
    - _Requirements: 2.4_
  - [ ]* 5.3 编写面板折叠切换属性测试
    - **Property 6: Panel Collapse Toggle**
    - **Validates: Requirements 2.4**
  - [ ]* 5.4 编写账号选择状态更新属性测试
    - **Property 4: Account Selection State Update**
    - **Validates: Requirements 2.2**

- [x] 6. 重构 OperationPanel 组件
  - [x] 6.1 重构 MemberFrame 为 OperationPanel
    - 使用新主题工厂函数
    - 优化布局结构
    - _Requirements: 3.1, 3.3_
  - [x] 6.2 实现进度显示组件
    - 显示百分比、当前/总数
    - 支持不确定状态
    - _Requirements: 6.1, 6.2, 6.3_
  - [ ]* 6.3 编写操作控制状态属性测试
    - **Property 9: Operation Control States**
    - **Validates: Requirements 3.3**
  - [ ]* 6.4 编写进度显示准确性属性测试
    - **Property 15: Progress Display Accuracy**
    - **Validates: Requirements 3.4, 6.1, 6.3**

- [x] 7. Checkpoint - 确保面板组件测试通过
  - 运行所有测试，确保通过
  - 如有问题，询问用户

- [x] 8. 重构 MainWindow 组件
  - [x] 8.1 重构 MainWindow 布局结构
    - 实现 HeaderBar、ContentArea、LogPanel 三区域布局
    - 使用 grid 布局管理器
    - _Requirements: 1.1, 1.3_
  - [x] 8.2 实现响应式布局逻辑
    - 绑定 <Configure> 事件
    - 根据窗口大小调整组件比例
    - _Requirements: 1.2, 7.1, 7.2_
  - [x] 8.3 实现最小窗口尺寸限制
    - 设置 minsize
    - 处理边界情况
    - _Requirements: 7.3_
  - [ ]* 8.4 编写布局结构完整性属性测试
    - **Property 1: Layout Structure Integrity**
    - **Validates: Requirements 1.1**
  - [ ]* 8.5 编写响应式布局属性测试
    - **Property 2: Responsive Layout Proportions**
    - **Validates: Requirements 1.2, 7.1, 7.2, 7.4**
  - [ ]* 8.6 编写最小窗口尺寸属性测试
    - **Property 18: Minimum Window Size Enforcement**
    - **Validates: Requirements 7.3**

- [x] 9. 实现状态管理
  - [x] 9.1 创建 AppState 数据类
    - 定义应用状态字段
    - 实现状态更新方法
    - _Requirements: 9.1, 9.2_
  - [x] 9.2 实现登录状态传播机制
    - LoginPanel 登录/登出时通知 MainWindow
    - MainWindow 更新依赖组件状态
    - _Requirements: 2.3, 9.3_
  - [ ]* 9.3 编写登录状态传播属性测试
    - **Property 5: Login State Propagation**
    - **Validates: Requirements 2.3, 9.3**

- [x] 10. 实现错误处理
  - [x] 10.1 创建 ErrorState 工具类
    - 实现 show_inline_error, show_toast_error, show_dialog_error
    - _Requirements: 9.4_
  - [ ]* 10.2 编写错误状态处理属性测试
    - **Property 19: Error State Handling**
    - **Validates: Requirements 9.4**

- [x] 11. 实现无障碍功能
  - [x] 11.1 添加键盘导航支持
    - 设置 Tab 顺序
    - 添加焦点指示器样式
    - _Requirements: 10.1, 10.3_
  - [x] 11.2 添加语义标签
    - 为主要组件设置 accessible name
    - _Requirements: 10.4_
  - [ ]* 11.3 编写键盘导航属性测试
    - **Property 17: Keyboard Navigation**
    - **Validates: Requirements 10.1**

- [x] 12. 日志自动滚动优化
  - [x] 12.1 优化日志自动滚动逻辑
    - 确保新日志添加时滚动到底部
    - 用户手动滚动时暂停自动滚动
    - _Requirements: 4.2_
  - [ ]* 12.2 编写日志自动滚动属性测试
    - **Property 11: Log Auto-Scroll Behavior**
    - **Validates: Requirements 4.2**

- [ ] 13. Final Checkpoint - 确保所有测试通过
  - 运行完整测试套件
  - 验证所有属性测试通过
  - 如有问题，询问用户

## Notes

- 标记 `*` 的任务为可选测试任务，可跳过以加快 MVP 开发
- 每个任务引用具体需求以确保可追溯性
- Checkpoint 任务用于增量验证
- 属性测试验证通用正确性属性
- 单元测试验证具体示例和边界情况
