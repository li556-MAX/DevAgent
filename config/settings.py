# -*- coding: utf-8 -*-
"""
全局配置中心
从 .env 文件加载敏感配置，其余为常量定义
"""

import os
import sys

# ==================== 项目基础 ====================
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_NAME = "DevAgent"
VERSION = "2.0.0"

# ==================== .env 配置加载 ====================
try:
    from utils.env_loader import load_env
    load_env()
except ImportError:
    # 首次启动时 utils 可能尚未就绪
    pass

# ==================== LLM 模型配置 ====================
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "deepseek")  # deepseek / claude / qianwen
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "4096"))
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "60"))

# ==================== 工作目录配置 ====================
WORK_DIR = os.getenv("WORK_DIR", PROJECT_ROOT)

# ==================== 文件操作配置 ====================
CODE_FILE_EXTENSIONS = {
    '.py': 'Python', '.js': 'JavaScript', '.jsx': 'React JSX',
    '.ts': 'TypeScript', '.tsx': 'React TSX', '.java': 'Java',
    '.cpp': 'C++', '.c': 'C', '.h': 'C Header', '.go': 'Go',
    '.rs': 'Rust', '.rb': 'Ruby', '.php': 'PHP', '.swift': 'Swift',
    '.kt': 'Kotlin', '.cs': 'C#', '.html': 'HTML', '.css': 'CSS',
    '.scss': 'SCSS', '.json': 'JSON', '.xml': 'XML',
    '.yaml': 'YAML', '.yml': 'YAML', '.md': 'Markdown',
    '.txt': 'Text', '.sh': 'Shell', '.bash': 'Bash', '.sql': 'SQL',
}
DEFAULT_ENCODING = 'utf-8'
MAX_FILE_LINES = 10000

# ==================== Git 配置 ====================
DEFAULT_COMMIT_TEMPLATE = "{type}: {summary}"
GIT_COMMIT_TYPES = {
    'feat': '新功能', 'fix': '修复bug', 'docs': '文档更新',
    'style': '代码格式', 'refactor': '重构', 'test': '测试',
    'chore': '构建/工具',
}
GIT_STATUS_MAP = {
    'M': '已修改', 'A': '新增', 'D': '已删除', 'R': '重命名',
    'C': '复制', 'U': '未合并', '?': '未跟踪', '!': '已忽略',
}
GIT_PROTECTED_BRANCHES = ['main', 'master', 'develop', 'production']

# ==================== 终端命令配置 ====================
COMMAND_TIMEOUT = int(os.getenv("COMMAND_TIMEOUT", "30"))
SHELL_TYPES = {'nt': 'cmd.exe', 'posix': '/bin/bash'}

# ==================== 代码审查配置 ====================
CODE_REVIEW_RULES = {
    'max_line_length': 120, 'max_function_lines': 50,
    'max_file_lines': 500, 'max_params': 5, 'nested_depth': 4,
}
CODE_SMELL_PATTERNS = {
    'long_line': r'^.{120,}$',
    'todo_fixme': r'#\s*(TODO|FIXME|HACK|XXX)\b',
    'magic_number': r'(?<!\w)\d{3,}(?!\w)',
    'empty_except': r'except\s*:',
    'bare_raise': r'raise\s*$',
    'global_var': r'^global\s+',
}
REVIEW_WEIGHTS = {
    'style': 0.2, 'complexity': 0.3,
    'potential_bugs': 0.3, 'best_practices': 0.2,
}

# ==================== 安全策略配置 ====================
SECURITY_ENABLED = os.getenv("SECURITY_ENABLED", "true").lower() == "true"
PERMISSION_LEVEL = os.getenv("PERMISSION_LEVEL", "restricted")
SANDBOX_DIRS = [WORK_DIR]
BLOCKED_PATHS = [
    '.env', '.env.local', '.env.production',
    '.git/config', '.git/HEAD', '.ssh', '.gnupg',
    'venv', '__pycache__',
]
BLOCKED_COMMANDS = [
    cmd.strip() for cmd in
    os.getenv("BLOCKED_COMMANDS", "rm -rf /,rm -rf /*,del /s /q,format c:,shutdown,reboot").split(",")
    if cmd.strip()
]
CONFIRM_BEFORE_PUSH = True
CONFIRM_BEFORE_DESTRUCTIVE = True
AUDIT_LOG_ENABLED = True
AUDIT_LOG_PATH = os.path.join(PROJECT_ROOT, 'logs', 'audit.log')
MAX_COMMAND_TIMEOUT = 120

# ==================== 日志配置 ====================
LOG_DIR = os.path.join(PROJECT_ROOT, 'logs')
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = '%(asctime)s [%(levelname)s] %(name)s: %(message)s'

# ==================== 意图识别关键词 ====================
INTENT_KEYWORDS = {
    'file_read': ['读取', '查看文件', '显示文件', '打开文件', 'read', 'show', 'cat', 'type'],
    'file_create': ['创建文件', '新建文件', '写入文件', '生成文件', 'create file', 'new file', 'write'],
    'file_modify': ['修改文件', '编辑文件', '替换', 'replace', 'modify', 'edit'],
    'file_list': ['遍历', '列出目录', '文件列表', 'list', 'ls', 'dir', 'find'],
    'file_search': ['搜索', '查找内容', 'grep', 'search', '全局替换'],
    'git_status': ['git状态', '变更', 'git status', 'changes', 'diff'],
    'git_commit': ['提交代码', 'git commit', '自动提交'],
    'git_push': ['推送', 'push', 'git push', '上传到github'],
    'git_pull': ['拉取', 'pull', 'git pull', '同步远程'],
    'git_branch': ['创建分支', '切换分支', 'git branch', '新建分支'],
    'git_full': ['提交推送', 'git提交', '一键推送', 'commit and push'],
    'git_conflict': ['冲突', '合并冲突', 'conflict'],
    'cmd_execute': ['执行', '运行命令', 'run', 'exec', 'execute', 'shell'],
    'cmd_install': ['安装依赖', 'pip install', '安装包', 'install'],
    'cmd_env': ['环境检测', '检查环境', 'python版本', 'git版本'],
    'code_review': ['审查代码', '代码审查', 'review', '代码质量', '找bug'],
    'code_test': ['生成测试', '单元测试', '写测试', 'unittest', 'pytest'],
    'code_comment': ['补注释', '添加注释', '生成注释', 'docstring'],
    'code_refactor': ['重构', '优化代码', 'refactor', '代码优化'],
    'generate_readme': ['生成readme', '生成文档', '自述文件', 'readme'],
    'help': ['帮助', 'help', '用法', 'usage'],
    'quit': ['退出', 'quit', 'exit', 'bye'],
    'security_status': ['安全状态', 'security', '安全配置'],
    'audit_log': ['审计日志', 'audit', '操作记录'],
    'permission': ['权限', 'permission'],
}

# ==================== 显示配置 ====================
PROMPT = "DevAgent> "
WELCOME_MESSAGE = f"""
{'='*60}
  DevAgent v{VERSION} - 本地开发智能助手
  功能：文件操作 | Git管理 | 终端命令 | LLM代码辅助 | 文档生成
  输入 'help' 查看帮助，'quit' 退出
{'='*60}
"""
HELP_MESSAGE = f"""
DevAgent v{VERSION} 使用帮助：

【文件操作】
  读取 xxx.py 的内容          - 读取文件
  创建 test.md 文件，写入内容  - 创建文件
  列出当前目录所有 py 文件     - 遍历目录
  搜索 xxx 目录下的 关键词     - 内容搜索
  全局替换 old 为 new          - 批量替换

【Git 操作】
  查看 git 状态               - 变更查看
  自动提交所有变更             - 智能 commit
  推送到远程仓库               - git push
  拉取远程代码                 - git pull
  创建 dev 分支               - 创建分支
  提交并推送所有变更           - 完整流程

【终端命令】
  执行 dir / ls -la            - 运行命令
  安装依赖 requests            - pip install
  环境检测                     - 检查 Python/Git

【LLM 代码辅助】(需要配置 API Key)
  审查 main.py 的代码质量      - AI 代码审查
  为 main.py 生成单元测试      - AI 生成测试
  补充 main.py 的注释          - AI 补注释
  重构 main.py 的代码          - AI 重构建议

【文档生成】
  生成 README                  - 自动生成项目文档

【安全】
  安全状态                     - 查看安全配置
  审计日志                     - 查看操作记录
  权限                         - 查看权限级别
"""
