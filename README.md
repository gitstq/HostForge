<div align="center">

# ⚡ HostForge

**Lightweight Local Development Domain Intelligent Routing Engine**
**轻量级本地开发域名智能路由引擎**

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Version-1.0.0-orange.svg)](https://github.com/gitstq/HostForge/releases)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-red.svg)]()

[English](#english) | [简体中文](#简体中文) | [繁體中文](#繁體中文)

</div>

---

<a id="english"></a>

## 🎉 Introduction

**HostForge** is a lightweight local development domain routing engine that replaces messy port numbers with clean, memorable `.localhost` domain names.

**Tired of remembering which port runs which service?** HostForge lets you access all your local dev servers through intuitive URLs like:

- `https://myapp.localhost` → instead of `http://localhost:3000`
- `https://api.localhost` → instead of `http://localhost:8080`
- `https://admin.localhost` → instead of `http://localhost:5173`

### ✨ Key Differentiators

| Feature | HostForge | Others |
|---------|-----------|--------|
| **Core Dependencies** | ✅ Zero external deps | Often requires Node.js |
| **Auto Discovery** | ✅ Smart service detection | Manual config only |
| **SSL/TLS** | ✅ Auto-generated certs | Manual setup |
| **Config Hot-Reload** | ✅ No restart needed | Requires restart |
| **Language** | Pure Python | TypeScript/Node.js |
| **Platform** | Cross-platform | Platform-specific |

---

## ✨ Core Features

- 🎯 **Domain-Based Routing** — Map subdomains to local services with clean URLs
- 🔍 **Smart Auto-Discovery** — Automatically detects running dev servers (Vite, Next.js, Express, etc.)
- 🔒 **Auto SSL/TLS** — Generates local CA and domain certificates automatically
- 📝 **YAML Configuration** — Simple, human-readable config with hot-reload support
- 📊 **Real-Time Dashboard** — Terminal UI showing active routes and access logs
- 🚀 **Zero Dependencies** — Pure Python, no external packages required
- 🔄 **Hot Config Reload** — Modify config without restarting the server
- 🌐 **Cross-Platform** — Works on macOS, Windows, and Linux

---

## 🚀 Quick Start

### Installation

```bash
# Install via pip (recommended)
pip install hostforge

# Or install from source
git clone https://github.com/gitstq/HostForge.git
cd HostForge
pip install -e .
```

### Initialize Configuration

```bash
hostforge init
```

This creates a `hostforge.yaml` config file. Edit it to add your routes:

```yaml
routes:
  myapp:
    target: http://localhost:3000
    description: "My React application"
  api:
    target: http://localhost:8080
    description: "Backend API server"
  admin:
    target: http://localhost:5173
    description: "Admin dashboard"
```

### Start HostForge

```bash
# Start with SSL (default port 443, requires admin/root)
sudo hostforge start

# Start on a non-privileged port
hostforge start --port 8443

# Start without SSL
hostforge start --no-ssl --port 8080
```

### Access Your Services

Open your browser and navigate to:
- `https://myapp.localhost:8443`
- `https://api.localhost:8443`
- `https://admin.localhost:8443`

---

## 📖 Detailed Usage Guide

### CLI Commands

```bash
# Show version
hostforge --version

# Initialize config file
hostforge init [--config path/to/config.yaml]

# Start the proxy server
hostforge start [--config path] [--port PORT] [--no-ssl]

# List configured routes
hostforge routes

# Manage CA certificates
hostforge ca create    # Create local CA
hostforge ca install   # Show installation instructions
hostforge ca info      # Check CA status
```

### Auto-Discovery

HostForge automatically scans common development ports and identifies running services:

| Port | Typical Service |
|------|----------------|
| 3000 | React / Next.js / Express |
| 5173 | Vite |
| 8080 | Spring Boot / Angular |
| 4200 | Angular CLI |
| 4000 | GraphQL |
| 5000 | Flask / Laravel |
| 9000 | PHP / Nuxt |

Discovered services are automatically assigned `.localhost` subdomains.

### SSL Certificate Setup

To avoid browser security warnings, install the HostForge CA certificate:

```bash
# Create CA certificate
hostforge ca create

# Show installation instructions
hostforge ca install
```

**macOS:**
1. Open Keychain Access
2. File → Import Items → select `~/.hostforge/certs/hostforge-ca.crt`
3. Find "HostForge Local CA" → double-click → Trust → Always Trust

**Windows:**
1. Double-click the `.crt` file
2. Install Certificate → Local Machine
3. Place in "Trusted Root Certification Authorities"

**Linux (Ubuntu/Debian):**
```bash
sudo cp ~/.hostforge/certs/hostforge-ca.crt /usr/local/share/ca-certificates/
sudo update-ca-certificates
```

### Configuration Reference

```yaml
hostforge:
  port: 443                    # Proxy server port
  host: 0.0.0.0                # Bind address
  tld: localhost               # Top-level domain

  ssl:
    enabled: true              # Enable SSL/TLS
    cert_dir: "~/.hostforge/certs"
    ca_validity_days: 3650     # CA cert validity (10 years)
    cert_validity_days: 365    # Domain cert validity (1 year)

  auto_discover:
    enabled: true              # Enable auto-discovery
    scan_interval: 10          # Scan every 10 seconds
    common_ports:              # Ports to scan
      - 3000
      - 5173
      - 8080

  access_log:
    enabled: true
    max_entries: 1000          # Max log entries to keep

routes:
  # subdomain:
  #   target: http://localhost:PORT
  #   description: "Service description"
```

---

## 💡 Design Philosophy & Roadmap

### Design Principles

1. **Zero Dependencies** — Core functionality uses only Python standard library
2. **Convention Over Configuration** — Sensible defaults, auto-discovery out of the box
3. **Developer Experience First** — Clean URLs, real-time dashboard, hot-reload
4. **Security Aware** — Auto-generated TLS certificates, proper CA management

### Roadmap

- [ ] **v1.1** — WebSocket proxy support
- [ ] **v1.2** — HTTP/2 push support
- [ ] **v1.3** — Docker Compose integration
- [ ] **v1.4** — GUI configuration tool
- [ ] **v2.0** — Plugin system for custom middleware

---

## 📦 Installation & Deployment

### From PyPI

```bash
pip install hostforge
```

### From Source

```bash
git clone https://github.com/gitstq/HostForge.git
cd HostForge
pip install -e .
```

### Requirements

- Python 3.8+
- (Optional) `cryptography` package for enhanced SSL cert generation

### Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run with coverage
pytest --cov=hostforge
```

---

## 🤝 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

1. Fork the repository
2. Create a feature branch (`git checkout -b feat/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feat/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<div align="center">

**Made with ❤️ by [gitstq](https://github.com/gitstq)**

**If you find this project helpful, please give it a ⭐ star!**

</div>

---

<a id="简体中文"></a>

## 🎉 项目介绍

**HostForge** 是一款轻量级本地开发域名智能路由引擎，用简洁易记的 `.localhost` 域名替代混乱的端口号。

**还在为记不住哪个端口跑哪个服务而烦恼吗？** HostForge 让你通过直观的 URL 访问所有本地开发服务器：

- `https://myapp.localhost` → 替代 `http://localhost:3000`
- `https://api.localhost` → 替代 `http://localhost:8080`
- `https://admin.localhost` → 替代 `http://localhost:5173`

### ✨ 差异化亮点

| 特性 | HostForge | 其他方案 |
|------|-----------|----------|
| **核心依赖** | ✅ 零外部依赖 | 通常需要 Node.js |
| **自动发现** | ✅ 智能服务检测 | 仅手动配置 |
| **SSL/TLS** | ✅ 自动生成证书 | 需手动配置 |
| **配置热重载** | ✅ 无需重启 | 需要重启 |
| **开发语言** | 纯 Python | TypeScript/Node.js |
| **跨平台** | ✅ 全平台兼容 | 特定平台 |

---

## ✨ 核心特性

- 🎯 **域名路由** — 将子域名映射到本地服务，告别端口号
- 🔍 **智能自动发现** — 自动检测运行中的开发服务器（Vite、Next.js、Express 等）
- 🔒 **自动 SSL/TLS** — 自动生成本地 CA 和域名证书
- 📝 **YAML 配置** — 简洁可读的配置文件，支持热重载
- 📊 **实时仪表盘** — 终端 UI 展示活跃路由和访问日志
- 🚀 **零依赖** — 纯 Python 实现，无需安装任何外部包
- 🔄 **热重载** — 修改配置无需重启服务器
- 🌐 **跨平台** — 支持 macOS、Windows 和 Linux

---

## 🚀 快速开始

### 安装

```bash
# 通过 pip 安装（推荐）
pip install hostforge

# 或从源码安装
git clone https://github.com/gitstq/HostForge.git
cd HostForge
pip install -e .
```

### 初始化配置

```bash
hostforge init
```

这会创建一个 `hostforge.yaml` 配置文件。编辑它来添加路由：

```yaml
routes:
  myapp:
    target: http://localhost:3000
    description: "我的 React 应用"
  api:
    target: http://localhost:8080
    description: "后端 API 服务"
  admin:
    target: http://localhost:5173
    description: "管理后台"
```

### 启动 HostForge

```bash
# 启动（默认端口 443，需要管理员权限）
sudo hostforge start

# 使用非特权端口启动
hostforge start --port 8443

# 不使用 SSL 启动
hostforge start --no-ssl --port 8080
```

### 访问你的服务

在浏览器中打开：
- `https://myapp.localhost:8443`
- `https://api.localhost:8443`
- `https://admin.localhost:8443`

---

## 📖 详细使用指南

### CLI 命令

```bash
# 查看版本
hostforge --version

# 初始化配置文件
hostforge init [--config 路径/配置.yaml]

# 启动代理服务器
hostforge start [--config 路径] [--port 端口] [--no-ssl]

# 查看已配置路由
hostforge routes

# 管理 CA 证书
hostforge ca create    # 创建本地 CA
hostforge ca install   # 显示安装说明
hostforge ca info      # 查看 CA 状态
```

### 自动发现

HostForge 会自动扫描常见开发端口并识别运行中的服务：

| 端口 | 典型服务 |
|------|----------|
| 3000 | React / Next.js / Express |
| 5173 | Vite |
| 8080 | Spring Boot / Angular |
| 4200 | Angular CLI |
| 4000 | GraphQL |
| 5000 | Flask / Laravel |
| 9000 | PHP / Nuxt |

发现的服务会自动分配 `.localhost` 子域名。

### SSL 证书安装

为避免浏览器安全警告，请安装 HostForge CA 证书：

```bash
# 创建 CA 证书
hostforge ca create

# 显示安装说明
hostforge ca install
```

**macOS：**
1. 打开「钥匙串访问」
2. 文件 → 导入项目 → 选择 `~/.hostforge/certs/hostforge-ca.crt`
3. 找到 "HostForge Local CA" → 双击 → 信任 → 始终信任

**Windows：**
1. 双击 `.crt` 文件
2. 安装证书 → 本地计算机
3. 放入「受信任的根证书颁发机构」

**Linux (Ubuntu/Debian)：**
```bash
sudo cp ~/.hostforge/certs/hostforge-ca.crt /usr/local/share/ca-certificates/
sudo update-ca-certificates
```

---

## 💡 设计思路与迭代规划

### 设计理念

1. **零依赖** — 核心功能仅使用 Python 标准库
2. **约定优于配置** — 合理的默认值，开箱即用的自动发现
3. **开发者体验优先** — 简洁 URL、实时仪表盘、热重载
4. **安全意识** — 自动生成 TLS 证书、完善的 CA 管理

### 迭代规划

- [ ] **v1.1** — WebSocket 代理支持
- [ ] **v1.2** — HTTP/2 推送支持
- [ ] **v1.3** — Docker Compose 集成
- [ ] **v1.4** — GUI 配置工具
- [ ] **v2.0** — 插件系统，支持自定义中间件

---

## 📦 安装与部署

### 从 PyPI 安装

```bash
pip install hostforge
```

### 从源码安装

```bash
git clone https://github.com/gitstq/HostForge.git
cd HostForge
pip install -e .
```

### 环境要求

- Python 3.8+
- （可选）`cryptography` 包，用于增强 SSL 证书生成

### 开发

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
pytest

# 运行覆盖率测试
pytest --cov=hostforge
```

---

## 🤝 贡献指南

欢迎贡献！请查看 [CONTRIBUTING.md](CONTRIBUTING.md) 了解详细指南。

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feat/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: add amazing feature'`)
4. 推送分支 (`git push origin feat/amazing-feature`)
5. 发起 Pull Request

---

## 📄 开源协议

本项目基于 MIT 协议开源 - 详见 [LICENSE](LICENSE) 文件。

---

<div align="center">

**由 [gitstq](https://github.com/gitstq) 用 ❤️ 打造**

**如果这个项目对你有帮助，请给它一个 ⭐ 星标！**

</div>

---

<a id="繁體中文"></a>

## 🎉 專案介紹

**HostForge** 是一款輕量級本地開發域名智慧路由引擎，用簡潔易記的 `.localhost` 域名替代混亂的連接埠號。

**還在為記不住哪個連接埠跑哪個服務而煩惱嗎？** HostForge 讓你透過直觀的 URL 存取所有本地開發伺服器：

- `https://myapp.localhost` → 替代 `http://localhost:3000`
- `https://api.localhost` → 替代 `http://localhost:8080`
- `https://admin.localhost` → 替代 `http://localhost:5173`

### ✨ 差異化亮點

| 特性 | HostForge | 其他方案 |
|------|-----------|----------|
| **核心依賴** | ✅ 零外部依賴 | 通常需要 Node.js |
| **自動發現** | ✅ 智慧服務偵測 | 僅手動配置 |
| **SSL/TLS** | ✅ 自動產生憑證 | 需手動配置 |
| **設定熱重載** | ✅ 無需重啟 | 需要重啟 |
| **開發語言** | 純 Python | TypeScript/Node.js |
| **跨平台** | ✅ 全平台相容 | 特定平台 |

---

## ✨ 核心特性

- 🎯 **域名路由** — 將子域名對應到本地服務，告別連接埠號
- 🔍 **智慧自動發現** — 自動偵測運行中的開發伺服器（Vite、Next.js、Express 等）
- 🔒 **自動 SSL/TLS** — 自動產生本地 CA 和域名憑證
- 📝 **YAML 設定** — 簡潔可讀的設定檔，支援熱重載
- 📊 **即時儀表板** — 終端 UI 展示活躍路由和存取日誌
- 🚀 **零依賴** — 純 Python 實現，無需安裝任何外部套件
- 🔄 **熱重載** — 修改設定無需重啟伺服器
- 🌐 **跨平台** — 支援 macOS、Windows 和 Linux

---

## 🚀 快速開始

### 安裝

```bash
# 透過 pip 安裝（推薦）
pip install hostforge

# 或從原始碼安裝
git clone https://github.com/gitstq/HostForge.git
cd HostForge
pip install -e .
```

### 初始化設定

```bash
hostforge init
```

這會建立一個 `hostforge.yaml` 設定檔。編輯它來新增路由：

```yaml
routes:
  myapp:
    target: http://localhost:3000
    description: "我的 React 應用"
  api:
    target: http://localhost:8080
    description: "後端 API 服務"
  admin:
    target: http://localhost:5173
    description: "管理後台"
```

### 啟動 HostForge

```bash
# 啟動（預設連接埠 443，需要管理員權限）
sudo hostforge start

# 使用非特權連接埠啟動
hostforge start --port 8443

# 不使用 SSL 啟動
hostforge start --no-ssl --port 8080
```

### 存取你的服務

在瀏覽器中開啟：
- `https://myapp.localhost:8443`
- `https://api.localhost:8443`
- `https://admin.localhost:8443`

---

## 📖 詳細使用指南

### CLI 指令

```bash
# 查看版本
hostforge --version

# 初始化設定檔
hostforge init [--config 路徑/設定.yaml]

# 啟動代理伺服器
hostforge start [--config 路徑] [--port 連接埠] [--no-ssl]

# 查看已配置路由
hostforge routes

# 管理 CA 憑證
hostforge ca create    # 建立本地 CA
hostforge ca install   # 顯示安裝說明
hostforge ca info      # 查看 CA 狀態
```

### 自動發現

HostForge 會自動掃描常見開發連接埠並識別運行中的服務：

| 連接埠 | 典型服務 |
|--------|----------|
| 3000 | React / Next.js / Express |
| 5173 | Vite |
| 8080 | Spring Boot / Angular |
| 4200 | Angular CLI |
| 4000 | GraphQL |
| 5000 | Flask / Laravel |
| 9000 | PHP / Nuxt |

發現的服務會自動分配 `.localhost` 子域名。

### SSL 憑證安裝

為避免瀏覽器安全警告，請安裝 HostForge CA 憑證：

```bash
# 建立 CA 憑證
hostforge ca create

# 顯示安裝說明
hostforge ca install
```

**macOS：**
1. 開啟「鑰匙圈存取」
2. 檔案 → 匯入項目 → 選擇 `~/.hostforge/certs/hostforge-ca.crt`
3. 找到 "HostForge Local CA" → 雙擊 → 信任 → 永遠信任

**Windows：**
1. 雙擊 `.crt` 檔案
2. 安裝憑證 → 本機電腦
3. 放入「受信任的根憑證授權單位」

**Linux (Ubuntu/Debian)：**
```bash
sudo cp ~/.hostforge/certs/hostforge-ca.crt /usr/local/share/ca-certificates/
sudo update-ca-certificates
```

---

## 💡 設計思路與迭代規劃

### 設計理念

1. **零依賴** — 核心功能僅使用 Python 標準函式庫
2. **約定優於配置** — 合理的預設值，開箱即用的自動發現
3. **開發者體驗優先** — 簡潔 URL、即時儀表板、熱重載
4. **安全意識** — 自動產生 TLS 憑證、完善的 CA 管理

### 迭代規劃

- [ ] **v1.1** — WebSocket 代理支援
- [ ] **v1.2** — HTTP/2 推送支援
- [ ] **v1.3** — Docker Compose 整合
- [ ] **v1.4** — GUI 設定工具
- [ ] **v2.0** — 外掛系統，支援自訂中介軟體

---

## 📦 安裝與部署

### 從 PyPI 安裝

```bash
pip install hostforge
```

### 從原始碼安裝

```bash
git clone https://github.com/gitstq/HostForge.git
cd HostForge
pip install -e .
```

### 環境需求

- Python 3.8+
- （選用）`cryptography` 套件，用於增強 SSL 憑證產生

### 開發

```bash
# 安裝開發依賴
pip install -e ".[dev]"

# 執行測試
pytest

# 執行覆蓋率測試
pytest --cov=hostforge
```

---

## 🤝 貢獻指南

歡迎貢獻！請查看 [CONTRIBUTING.md](CONTRIBUTING.md) 了解詳細指南。

1. Fork 此儲存庫
2. 建立功能分支 (`git checkout -b feat/amazing-feature`)
3. 提交變更 (`git commit -m 'feat: add amazing feature'`)
4. 推送分支 (`git push origin feat/amazing-feature`)
5. 發起 Pull Request

---

## 📄 開源授權

本專案基於 MIT 協議開源 - 詳見 [LICENSE](LICENSE) 檔案。

---

<div align="center">

**由 [gitstq](https://github.com/gitstq) 用 ❤️ 打造**

**如果這個專案對你有幫助，請給它一個 ⭐ 星標！**

</div>
