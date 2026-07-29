# DevAgent - 本地开发智能助手

> 面向程序员的本地 AI Agent 工具，用自然语言指令驱动开发自动化

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-35%20passed-brightgreen.svg)](#测试)

## 项目简介

DevAgent 是一个本地运行的 AI 开发助手，通过自然语言指令自动完成日常开发任务。它解决了开发者以下痛点：

- **重复操作**：批量文件处理、Git 提交推送、代码审查等手动操作耗时
- **上下文切换**：在终端、编辑器、Git 工具之间频繁切换打断心流
- **代码质量**：缺少自动化代码审查和测试生成工具
- **文档滞后**：项目文档更新不及时，README 编写繁琐

DevAgent 通过模块化 Skill 架构，将这些任务统一到一个命令行界面中，支持关键词匹配和 LLM 智能解析双模式。

## 技术栈

| 类别 | 技术 |
|------|------|
| 语言 | Python 3.8+（纯标准库，零必选依赖） |
| 架构 | 面向对象分层架构（Agent → Skill → Tool） |
| LLM | 兼容 DeepSeek / Claude / 通义千问（可选） |
| 安全 | 路径沙箱 + 命令过滤 + 审计日志 |
| 测试 | unittest（35 个测试用例） |
| 平台 | Windows CMD / Linux / macOS |

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/yourname/DevAgent.git
cd DevAgent
```

### 2. 创建虚拟环境

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

### 3. 安装依赖（可选）

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量（可选，启用 AI 功能）

```bash
cp .env.example .env
# 编辑 .env，填入你的 API Key
```

### 5. 启动

```bash
python main.py
# 或 Windows 一键启动
run.bat
```

## 全功能清单

### 文件操作 Skill

| 指令示例 | 功能 |
|----------|------|
| `读取 config.py 的内容` | 读取文件并显示带行号内容 |
| `创建 test.md 文件，写入 Hello` | 创建新文件 |
| `列出当前目录所有 py 文件` | 按后缀批量检索 |
| `搜索 src 目录下的 TODO` | 全局关键词搜索 |
| `全局替换 old_func 为 new_func` | 批量替换文件内容 |

### Git 自动化 Skill

| 指令示例 | 功能 |
|----------|------|
| `查看 git 状态` | 显示分支、变更文件、暂存状态 |
| `自动提交所有变更` | 根据修改内容自动生成规范 commit |
| `推送到远程仓库` | git push（受保护分支拦截） |
| `拉取远程代码` | git pull + 冲突检测 |
| `创建 dev 分支` | 创建并切换分支 |
| `提交并推送所有变更` | 完整工作流：status → add → commit → push |

### 终端命令 Skill

| 指令示例 | 功能 |
|----------|------|
| `执行 dir` / `执行 ls -la` | 运行 Shell/CMD 命令 |
| `安装依赖 requests` | 自动 pip install |
| `环境检测` | 检查 Python/Git/pip 版本 |

### LLM 代码辅助 Skill（需配置 API Key）

| 指令示例 | 功能 |
|----------|------|
| `审查 main.py 的代码质量` | AI 扫描 Bug、风格、性能问题 |
| `为 main.py 生成单元测试` | AI 自动生成 pytest 测试用例 |
| `补充 main.py 的注释` | AI 补全 docstring 和行内注释 |
| `重构 main.py 的代码` | AI 输出重构优化方案 |

### 文档生成 Skill

| 指令示例 | 功能 |
|----------|------|
| `生成 README` | 自动扫描项目结构生成 README.md |

### 安全管理

| 指令示例 | 功能 |
|----------|------|
| `安全状态` | 查看沙箱、权限、审计配置 |
| `审计日志` | 查看最近操作记录 |
| `权限` | 查看当前权限级别 |

## 实战案例

**输入一句自然语言，Agent 完整执行流程：**

```
DevAgent> 提交并推送所有变更

[OK] 分支: main | 2 个未暂存, 1 个未跟踪

[OK] 成功提交: fix: 修改 config.py

[OK] 成功推送到 origin/main
```

**Agent 内部执行流程：**

```
用户输入 → 意图识别（关键词匹配 "提交推送" → git_full）
         → 参数提取（remote=origin, branch=当前分支）
         → Skill 路由（GitSkill.can_handle('git_full')）
         → 执行流程：
            1. git status --porcelain（解析变更）
            2. git add -A（暂存所有）
            3. 自动生成 commit 信息（feat/fix/docs 分类）
            4. git commit -m
            5. git push origin main
         → 审计日志记录
         → 格式化输出
```

## 项目结构

```
DevAgent/
├── main.py                 # 程序入口
├── config/
│   └── settings.py         # 全局配置中心
├── base/
│   ├── agent_base.py       # Agent 核心调度
│   ├── skill_base.py       # Skill 抽象父类
│   └── llm_client.py       # LLM 多模型封装
├── skills/
│   ├── file_skill.py       # 文件操作
│   ├── git_skill.py        # Git 自动化
│   ├── cmd_skill.py        # 终端命令
│   ├── code_skill.py       # LLM 代码辅助
│   └── readme_skill.py     # README 生成
├── utils/
│   ├── security.py         # 安全校验
│   ├── logger.py           # 全局日志
│   ├── file_helper.py      # 文件工具
│   └── env_loader.py       # .env 加载
├── tests/                  # 单元测试（35 个用例）
├── docs/                   # 开发文档
├── logs/                   # 运行日志
├── .env.example            # 配置模板
├── requirements.txt        # 依赖清单
├── format.py               # 代码格式化脚本
└── run.bat                 # Windows 一键启动
```

## 拓展开发指南

### 新增自定义 Skill

1. 在 `skills/` 下创建新文件，如 `deploy_skill.py`
2. 继承 `BaseSkill`，实现 `can_handle()` 和 `execute()`
3. 在 `skills/__init__.py` 中注册到 `AVAILABLE_SKILLS`
4. 在 `config/settings.py` 的 `INTENT_KEYWORDS` 中添加意图关键词

详细教程见 [docs/custom_skill_dev.md](docs/custom_skill_dev.md)。

## 进阶拓展方向

- [ ] 对接 MCP 协议，封装为 VSCode Claude Code 插件可用的本地工具服务
- [ ] Gradio 可视化 Web UI 界面
- [ ] 支持更多 LLM（GPT-4、Gemini、本地 Ollama）
- [ ] 任务历史记录和回放
- [ ] 多项目管理
- [ ] CI/CD 集成

## 运行测试

```bash
python -m unittest discover -s tests -v
```

## 开源协议

[MIT License](LICENSE)
