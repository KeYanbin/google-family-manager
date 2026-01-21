# Google 家庭组自动管理工具

一个 Windows 桌面 GUI 应用程序，用于自动化管理 Google 家庭组成员。

## 功能特性

- 🔐 **会话优先登录策略** - 手动登录一次，自动复用会话
- 👥 **批量邀请成员** - 支持批量导入邮箱列表
- 📊 **实时进度显示** - 直观的进度条和操作日志
- 🛡️ **反检测技术** - 使用 DrissionPage 绕过自动化检测
- 🎨 **现代化界面** - Google Material Design 风格

## 系统要求

- Windows 10/11
- Python 3.10+
- Chrome 或 Edge 浏览器

## 快速开始

### 1. 安装依赖

```bash
# 创建虚拟环境
python -m venv venv
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

> **注意**: DrissionPage 会自动使用系统已安装的 Chrome 或 Edge 浏览器，无需额外安装浏览器驱动。

### 2. 运行应用

```bash
python -m src.main
```

## 使用说明

### 登录流程

1. 输入 Google 邮箱地址
2. 点击「登录」按钮
3. 在弹出的浏览器窗口中完成登录（包括 2FA 验证）
4. 登录成功后会话自动保存

### 添加家庭成员

1. 在邮箱列表框中输入待添加的邮箱（每行一个）
2. 或点击「从文件导入」加载邮箱列表
3. 点击「开始添加」执行批量邀请
4. 查看操作日志了解每个邮箱的处理结果

## 项目结构

```
google/
├── src/
│   ├── main.py              # 应用入口
│   ├── gui/                  # GUI 组件
│   │   ├── app.py            # 主应用类
│   │   ├── main_window.py    # 主窗口
│   │   ├── theme.py          # 主题配置
│   │   ├── workers.py        # 后台线程
│   │   ├── frames/           # 界面组件
│   │   └── widgets/          # 自定义控件
│   ├── automation/           # 自动化模块
│   │   ├── browser.py        # 浏览器管理 (DrissionPage)
│   │   ├── session.py        # 会话管理 (浏览器配置文件)
│   │   ├── google_auth.py    # 登录状态机
│   │   ├── family_manager.py # 家庭组管理
│   │   └── locators/         # 页面定位器
│   ├── auth/                 # 认证模块
│   ├── models/               # 数据模型
│   └── utils/                # 工具模块
├── config/                   # 配置文件
├── data/                     # 数据存储
├── tests/                    # 测试文件
├── requirements.txt          # 依赖列表
└── pyproject.toml            # 项目配置
```

## 配置说明

编辑 `config/settings.json` 自定义应用行为：

```json
{
    "browser": {
        "use_system_browser": true,  // 使用系统浏览器
        "headless": false            // 显示浏览器窗口
    },
    "operation": {
        "min_delay": 2,              // 最小操作延迟（秒）
        "max_delay": 5               // 最大操作延迟（秒）
    },
    "session": {
        "max_age_hours": 24          // 会话有效期（小时）
    }
}
```

## 技术说明

### 为什么使用 DrissionPage？

传统的 Playwright/Puppeteer 等自动化工具容易被 Google 检测为机器人，导致出现 "此浏览器或应用可能不安全" 的错误。

DrissionPage 的优势：
- 使用真实浏览器（Chrome/Edge），而非自动化专用浏览器
- 不暴露 `navigator.webdriver` 等自动化特征
- 基于浏览器配置文件存储会话，更接近真实用户行为
- 同步 API 设计，代码更简洁易读

### 会话持久化

- 每个账号使用独立的浏览器配置文件目录
- Cookie 和登录状态存储在浏览器原生配置中
- 下次登录时自动加载之前的会话

## 打包发布

```bash
# 安装 PyInstaller
pip install pyinstaller

# 打包
pyinstaller --onefile --windowed --name GoogleFamilyManager src/main.py
```

## 开发

### 运行测试

```bash
pytest tests/ -v
```

### 代码结构

- `automation/` - DrissionPage 浏览器自动化
- `gui/` - CustomTkinter GUI 组件
- `models/` - Pydantic 数据模型
- `utils/` - 配置、日志等工具

## 许可证

MIT License

## 免责声明

本工具仅供学习和个人使用，请遵守 Google 服务条款。
