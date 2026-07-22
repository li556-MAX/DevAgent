# DevAgent 本地开发智能助手

一款面向程序员的本地 AI Agent 工具，内置多组模块化 Skill，智能自主完成开发自动化任务。

## ✨ 特性

- 🤖 **智能调度**：自然语言指令，自动识别意图并执行
- 🧩 **模块化设计**：Skill 可插拔扩展，低耦合架构
- 📁 **文件操作**：读取、创建、修改、遍历项目文件
- 🔀 **Git 管理**：状态查看、自动 commit、一键推送
- 💻 **终端命令**：执行 Shell/CMD 命令，捕获输出
- 🔍 **代码审查**：代码质量检查、潜在 BUG 识别、优化建议
- 🪶 **轻量级**：仅依赖 Python 标准库，无需复杂部署

## 📐 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                     用户交互层 (main.py)                      │
│                 命令行 REPL 交互界面                          │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                   Agent 核心调度层 (agent/core.py)           │
│            意图识别 → Skill 路由 → 任务执行                   │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                      Skill 插件层 (skills/)                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ 文件操作  │ │ Git 操作 │ │ 终端命令 │ │ 代码审查 │       │
│  │ Skill    │ │ Skill    │ │ Skill    │ │ Skill    │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                     工具执行层                               │
│           文件系统 | Git CLI | Shell/CMD                     │
└─────────────────────────────────────────────────────────────┘
```

## 📁 项目结构

```
DevAgent/
├── agent/
│   ├── __init__.py
│   └── core.py              # Agent 任务调度核心逻辑
├── skills/                  # 全部技能模块
│   ├── __init__.py
│   ├── base_skill.py        # Skill 基类
│   ├── file_skill.py        # 文件操作技能
│   ├── git_skill.py         # Git 操作技能
│   ├── terminal_skill.py    # 终端命令技能
│   └── code_review_skill.py # 代码审查技能
├── config.py                # 基础配置
├── main.py                  # 程序入口
├── requirements.txt         # 依赖清单
└── README.md                # 项目文档
```

## 🚀 快速开始

### 环境要求

- Python 3.8+
- Git（用于 Git 操作功能）

### 安装步骤

```bash
# 1. 克隆或下载项目
cd DevAgent

# 2. （可选）创建虚拟环境
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 3. 安装依赖（可选，核心功能不需要）
pip install -r requirements.txt

# 4. 启动程序
python main.py
```

### 启动成功标志

```
╔══════════════════════════════════════════════════════════════╗
║                 DevAgent 本地开发智能助手                    ║
║                        v1.0.0                              ║
╠══════════════════════════════════════════════════════════════╣
║  功能：文件操作 | Git管理 | 终端命令 | 代码审查              ║
║  输入 'help' 查看帮助，'quit' 退出                          ║
╚══════════════════════════════════════════════════════════════╝

📂 工作目录: /path/to/DevAgent
🔧 已加载 4 个技能模块

DevAgent>
```

## 📖 使用指南

### 文件操作

```bash
# 读取文件内容
DevAgent> 读取 config.py 的内容

# 创建新文件
DevAgent> 创建 test.md 文件，写入 Hello World

# 遍历目录
DevAgent> 列出当前目录所有 py 文件
DevAgent> 遍历 src 目录的 js 文件
```

### Git 操作

```bash
# 查看 Git 状态
DevAgent> 查看 git 状态
DevAgent> git status

# 自动生成 commit 并提交
DevAgent> 自动提交所有变更
DevAgent> 提交代码

# 推送到远程
DevAgent> 推送到远程仓库
DevAgent> git push

# 完整流程（查看 → 提交 → 推送）
DevAgent> 提交并推送所有变更
DevAgent> git提交推送
```

### 终端命令

```bash
# 执行命令
DevAgent> 执行 dir
DevAgent> 运行 python --version
DevAgent> run ls -la
```

### 代码审查

```bash
# 审查单个文件
DevAgent> 审查 main.py 的代码质量
DevAgent> 检查 config.py

# 批量审查
DevAgent> 审查所有 py 文件
DevAgent> 检查当前目录代码
```

## 🧪 测试指令示例

### 测试 1：Git 工作流

```bash
# 查看当前项目 git 变更
DevAgent> 查看 git 状态

# 自动生成 commit 信息并提交
DevAgent> 自动提交所有变更

# 推送到远程仓库
DevAgent> 推送到远程仓库

# 或者一键完成
DevAgent> 提交并推送所有变更
```

### 测试 2：代码审查

```bash
# 遍历当前目录所有 js 文件，读取代码并做代码审查
DevAgent> 审查所有 py 文件

# 审查特定文件
DevAgent> 审查 skills/git_skill.py 的代码质量
```

### 测试 3：文件操作

```bash
# 创建 test.md 文件，写入一段项目记录文本
DevAgent> 创建 test.md 文件，写入 DevAgent 项目开发记录

# 验证文件创建
DevAgent> 读取 test.md 的内容
```

## 🔧 配置说明

配置文件位于 `config.py`，可以自定义以下内容：

- **文件类型**：支持的代码文件扩展名
- **Git 配置**：commit 模板、状态映射
- **终端配置**：命令超时时间、Shell 类型
- **代码审查规则**：行长度限制、函数长度限制、嵌套深度等
- **意图关键词**：自定义自然语言识别关键词

## 🎯 核心模块说明

### Agent 核心 (agent/core.py)

- **意图识别**：基于关键词匹配的自然语言理解
- **Skill 路由**：根据意图自动选择合适的 Skill
- **参数提取**：从用户输入中提取任务参数
- **结果格式化**：统一的响应格式

### Skill 基类 (skills/base_skill.py)

- **统一接口**：所有 Skill 继承同一基类
- **标准响应**：success/error/info 响应格式
- **可扩展性**：易于添加新的 Skill

### Git Skill (skills/git_skill.py)

- **状态查看**：解析 git status 输出
- **智能 commit**：根据变更自动生成规范 commit 信息
- **完整流程**：status → add → commit → push 一键完成

## 🚧 未来拓展方向

### 短期优化

- [ ] 支持更多编程语言的代码审查
- [ ] 添加 git log 查看功能
- [ ] 支持 git branch 管理
- [ ] 添加文件搜索功能（grep）

### 中期规划

- [ ] 集成 AI API 进行智能代码审查
- [ ] 支持自定义 Skill 插件
- [ ] 添加任务历史记录
- [ ] 支持配置文件热加载

### 长期愿景

- [ ] Web UI 界面
- [ ] 多项目管理
- [ ] CI/CD 集成
- [ ] 团队协作功能

## 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'feat: Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

### 代码规范

- 添加详细的中文注释
- 遵循 PEP 8 代码规范
- 确保模块之间低耦合

## 📄 许可证

MIT License

## 🙏 致谢

- Python 标准库
- 所有贡献者

---

**DevAgent** - 让开发更高效！ 🚀
