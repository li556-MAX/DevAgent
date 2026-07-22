# -*- coding: utf-8 -*-
"""
DevAgent 配置文件
定义项目全局配置常量
"""

import os

# ==================== 项目基础配置 ====================

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# 项目名称
PROJECT_NAME = "DevAgent"

# 版本号
VERSION = "1.0.0"

# ==================== 文件操作配置 ====================

# 支持的代码文件扩展名
CODE_FILE_EXTENSIONS = {
    '.py': 'Python',
    '.js': 'JavaScript',
    '.jsx': 'React JSX',
    '.ts': 'TypeScript',
    '.tsx': 'React TSX',
    '.java': 'Java',
    '.cpp': 'C++',
    '.c': 'C',
    '.h': 'C Header',
    '.go': 'Go',
    '.rs': 'Rust',
    '.rb': 'Ruby',
    '.php': 'PHP',
    '.swift': 'Swift',
    '.kt': 'Kotlin',
    '.cs': 'C#',
    '.html': 'HTML',
    '.css': 'CSS',
    '.scss': 'SCSS',
    '.json': 'JSON',
    '.xml': 'XML',
    '.yaml': 'YAML',
    '.yml': 'YAML',
    '.md': 'Markdown',
    '.txt': 'Text',
    '.sh': 'Shell',
    '.bash': 'Bash',
    '.sql': 'SQL',
}

# 文件读取默认编码
DEFAULT_ENCODING = 'utf-8'

# 文件读取最大行数限制（防止读取过大文件）
MAX_FILE_LINES = 10000

# ==================== Git 操作配置 ====================

# Git 默认提交信息模板
DEFAULT_COMMIT_TEMPLATE = "{type}: {summary}"

# Git 提交类型映射
GIT_COMMIT_TYPES = {
    'feat': '新功能',
    'fix': '修复bug',
    'docs': '文档更新',
    'style': '代码格式调整',
    'refactor': '重构',
    'test': '测试相关',
    'chore': '构建/工具相关',
}

# Git 状态映射
GIT_STATUS_MAP = {
    'M': '已修改',
    'A': '新增',
    'D': '已删除',
    'R': '重命名',
    'C': '复制',
    'U': '未合并',
    '?': '未跟踪',
    '!': '已忽略',
}

# ==================== 终端命令配置 ====================

# 命令执行超时时间（秒）
COMMAND_TIMEOUT = 30

# 支持的Shell类型
SHELL_TYPES = {
    'nt': 'cmd.exe',      # Windows
    'posix': '/bin/bash',  # Linux/Mac
}

# ==================== 代码审查配置 ====================

# 代码审查规则
CODE_REVIEW_RULES = {
    'max_line_length': 120,        # 最大行长度
    'max_function_lines': 50,      # 函数最大行数
    'max_file_lines': 500,         # 文件最大行数
    'max_params': 5,               # 函数最大参数数
    'nested_depth': 4,             # 最大嵌套深度
}

# 常见代码问题模式
CODE_SMELL_PATTERNS = {
    'long_line': r'^.{120,}$',
    'todo_fixme': r'#\s*(TODO|FIXME|HACK|XXX)\b',
    'magic_number': r'(?<!\w)\d{3,}(?!\w)',
    'empty_except': r'except\s*:',
    'bare_raise': r'raise\s*$',
    'global_var': r'^global\s+',
}

# 代码质量评分权重
REVIEW_WEIGHTS = {
    'style': 0.2,
    'complexity': 0.3,
    'potential_bugs': 0.3,
    'best_practices': 0.2,
}

# ==================== Agent 配置 ====================

# Agent 响应模板
RESPONSE_TEMPLATES = {
    'success': "✅ {message}",
    'error': "❌ {message}",
    'info': "ℹ️ {message}",
    'warning': "⚠️ {message}",
}

# 意图识别关键词映射
INTENT_KEYWORDS = {
    'file_read': ['读取', '查看', '显示', '打开', 'read', 'show', 'cat', 'type'],
    'file_create': ['创建', '新建', '写入', '生成', 'create', 'new', 'write', 'touch'],
    'file_modify': ['修改', '编辑', '更新', 'replace', 'modify', 'edit', 'update'],
    'file_list': ['遍历', '列出', '目录', '文件列表', 'list', 'ls', 'dir', 'find'],
    'git_status': ['git状态', '变更', 'git status', 'changes', 'diff'],
    'git_commit': ['提交', 'commit', 'git commit'],
    'git_push': ['推送', 'push', 'git push', '上传'],
    'git_full': ['git提交', 'git推送', '提交推送', 'commit and push'],
    'terminal': ['执行', '运行', '命令', 'run', 'exec', 'execute', 'shell', 'cmd'],
    'code_review': ['审查', '检查', 'review', 'analyze', '代码质量', '找bug'],
    'help': ['帮助', 'help', '用法', 'usage', '怎么用'],
    'quit': ['退出', 'quit', 'exit', 'bye', '再见'],
}

# ==================== 日志配置 ====================

# 日志级别
LOG_LEVEL = 'INFO'

# 日志格式
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# ==================== 显示配置 ====================

# 命令行提示符
PROMPT = "DevAgent> "

# 欢迎信息
WELCOME_MESSAGE = f"""
╔══════════════════════════════════════════════════════════════╗
║                 DevAgent 本地开发智能助手                    ║
║                        v{VERSION}                              ║
╠══════════════════════════════════════════════════════════════╣
║  功能：文件操作 | Git管理 | 终端命令 | 代码审查              ║
║  输入 'help' 查看帮助，'quit' 退出                          ║
╚══════════════════════════════════════════════════════════════╝
"""

# 帮助信息
HELP_MESSAGE = """
📖 DevAgent 使用帮助：

【文件操作】
  - 读取文件：读取 xxx.py 的内容
  - 创建文件：创建 test.md 文件，写入 Hello World
  - 遍历目录：列出当前目录所有 py 文件

【Git 操作】
  - 查看状态：查看 git 状态
  - 自动提交：自动生成 commit 信息并提交
  - 推送代码：推送到远程仓库
  - 完整流程：提交并推送所有变更

【终端命令】
  - 执行命令：执行 dir 命令
  - 运行脚本：运行 python test.py

【代码审查】
  - 审查文件：审查 main.py 的代码质量
  - 批量审查：审查所有 py 文件

【其他】
  - help：显示此帮助信息
  - quit/exit：退出程序
"""
