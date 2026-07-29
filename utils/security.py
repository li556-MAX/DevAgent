# -*- coding: utf-8 -*-
"""
安全策略模块
提供路径沙箱、命令过滤、审计日志三大安全组件
"""

import os
import re
import logging
from typing import Any, Dict, List, Optional, Tuple


class Sandbox:
    """
    路径沙箱
    限制文件操作只能在允许的目录范围内进行，防止目录穿越
    """

    def __init__(self, allowed_dirs: List[str] = None, blocked_paths: List[str] = None):
        """
        初始化沙箱

        Args:
            allowed_dirs: 允许操作的根目录列表
            blocked_paths: 敏感文件/目录的相对路径列表
        """
        from config.settings import SANDBOX_DIRS, BLOCKED_PATHS
        self._allowed_dirs = [
            os.path.abspath(d) for d in (allowed_dirs or SANDBOX_DIRS)
        ]
        self._blocked_paths = blocked_paths or BLOCKED_PATHS

    def is_allowed_path(self, path: str) -> Tuple[bool, str]:
        """
        检查路径是否在沙箱允许范围内

        Args:
            path: 要检查的路径

        Returns:
            Tuple[bool, str]: (是否允许, 原因)
        """
        from config.settings import SECURITY_ENABLED
        if not SECURITY_ENABLED:
            return True, "安全策略已禁用"

        abs_path = self.sanitize_path(path)
        if abs_path is None:
            return False, f"无效路径: {path}"

        # 检查是否在允许的目录内
        in_sandbox = any(abs_path.startswith(d) for d in self._allowed_dirs)
        if not in_sandbox:
            return False, f"路径超出沙箱范围: {abs_path}"

        # 检查是否是敏感路径
        for blocked in self._blocked_paths:
            blocked_abs = os.path.abspath(blocked)
            if abs_path == blocked_abs or abs_path.endswith(os.sep + blocked) or abs_path.endswith('/' + blocked):
                return False, f"访问被拒绝: {blocked} 是受保护的路径"

        return True, "路径检查通过"

    def sanitize_path(self, path: str) -> Optional[str]:
        """
        规范化路径，防止目录穿越

        Args:
            path: 原始路径

        Returns:
            Optional[str]: 规范化后的绝对路径
        """
        if not path or not path.strip():
            return None
        try:
            expanded = os.path.expanduser(os.path.expandvars(path))
            normalized = os.path.normpath(expanded)
            return os.path.abspath(normalized)
        except (ValueError, TypeError):
            return None

    @property
    def allowed_dirs(self) -> List[str]:
        return list(self._allowed_dirs)


class CommandFilter:
    """
    命令安全过滤器
    检测并拦截危险的终端命令
    """

    # 危险命令模式（正则，不区分大小写）
    DANGEROUS_PATTERNS = [
        (r'\brm\s+.*-[a-z]*r[a-z]*f', '递归强制删除文件'),
        (r'\brm\s+-[a-z]*f[a-z]*r', '递归强制删除文件'),
        (r'\brm\s+-rf\b', '递归强制删除文件'),
        (r'\brmdir\s+/s\s*/q', 'Windows 递归删除目录'),
        (r'\bdel\s+/[sS]\s+/[qQ]', 'Windows 静默删除文件'),
        (r'\bdel\s+/[fF]\s+/[qQ]', 'Windows 强制删除文件'),
        (r'\bformat\s+[a-zA-Z]:', '磁盘格式化'),
        (r'\bmkfs\b', '创建文件系统'),
        (r'\bfdisk\b', '磁盘分区操作'),
        (r'\bshutdown\b', '系统关机/重启'),
        (r'\breboot\b', '系统重启'),
        (r'\bhalt\b', '系统停机'),
        (r'\bchmod\s+777', '过于宽松的文件权限'),
        (r'\bchown\s+', '修改文件所有者'),
        (r'\bicacls\s+.*[/]grant', '修改 Windows 文件权限'),
        (r'\|\s*(bash|sh|zsh|cmd|powershell)', '通过管道执行脚本'),
        (r'curl\s+.*\|\s*(bash|sh)', '下载并执行脚本'),
        (r'wget\s+.*\|\s*(bash|sh)', '下载并执行脚本'),
        (r'\bnc\s+.*-e\b', '网络反向 shell'),
        (r'\bncat\s+.*-e\b', '网络反向 shell'),
        (r'\bkill\s+-9\s+1\b', '杀死 init 进程'),
        (r'\bkillall\s+', '批量终止进程'),
        (r'\btaskkill\s+/[fF]\s+/[iI]', 'Windows 强制终止进程'),
        (r'\breg\s+(delete|add)', 'Windows 注册表操作'),
        (r'>\s*/dev/sd', '写入磁盘设备'),
        (r'dd\s+.*of=/dev/', '直接写入磁盘设备'),
    ]

    def __init__(self, extra_blocked: List[str] = None):
        """
        初始化命令过滤器

        Args:
            extra_blocked: 额外的危险命令关键词
        """
        from config.settings import BLOCKED_COMMANDS
        self._compiled = [
            (re.compile(p, re.IGNORECASE), reason) for p, reason in self.DANGEROUS_PATTERNS
        ]
        self._extra_blocked = set(
            cmd.lower().strip() for cmd in (extra_blocked or BLOCKED_COMMANDS)
        )

    def is_safe_command(self, command: str) -> Tuple[bool, str]:
        """
        检查命令是否安全

        Args:
            command: 要检查的命令

        Returns:
            Tuple[bool, str]: (是否安全, 原因)
        """
        from config.settings import SECURITY_ENABLED
        if not SECURITY_ENABLED:
            return True, "安全策略已禁用"

        cmd = command.strip()
        if not cmd:
            return True, "空命令"

        # 黑名单关键词检查
        cmd_lower = cmd.lower()
        for blocked in self._extra_blocked:
            if blocked in cmd_lower:
                return False, f"命令被拦截: 包含被禁止的关键词 '{blocked}'"

        # 危险模式检查
        for pattern, reason in self._compiled:
            if pattern.search(cmd):
                return False, f"命令被拦截: {reason}"

        return True, "命令检查通过"


class AuditLog:
    """
    审计日志
    记录所有操作以便追踪和审查
    """

    def __init__(self, log_path: str = None, enabled: bool = None):
        from config.settings import AUDIT_LOG_PATH, AUDIT_LOG_ENABLED
        self._log_path = log_path or AUDIT_LOG_PATH
        self._enabled = enabled if enabled is not None else AUDIT_LOG_ENABLED
        self._logger = None
        if self._enabled:
            self._setup_logger()

    def _setup_logger(self):
        log_dir = os.path.dirname(self._log_path)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        self._logger = logging.getLogger('devagent.audit')
        self._logger.setLevel(logging.INFO)
        if not self._logger.handlers:
            handler = logging.FileHandler(self._log_path, encoding='utf-8')
            handler.setFormatter(logging.Formatter(
                '%(asctime)s | %(levelname)s | %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            ))
            self._logger.addHandler(handler)

    def log(self, action: str, target: str, result: str, details: str = '', level: str = 'INFO'):
        if not self._enabled or not self._logger:
            return
        message = f"[{action}] target={target} | result={result}"
        if details:
            message += f" | {details}"
        log_level = getattr(logging, level.upper(), logging.INFO)
        self._logger.log(log_level, message)

    def log_block(self, action: str, target: str, reason: str):
        self.log(action, target, 'BLOCKED', reason, level='WARNING')

    def log_success(self, action: str, target: str, details: str = ''):
        self.log(action, target, 'SUCCESS', details)

    def get_recent_logs(self, n: int = 20) -> List[str]:
        if not os.path.exists(self._log_path):
            return []
        try:
            with open(self._log_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            return [line.rstrip() for line in lines[-n:]]
        except Exception:
            return []


# ==================== 全局单例 ====================
sandbox = Sandbox()
command_filter = CommandFilter()
audit_log = AuditLog()


def check_file_access(path: str) -> Tuple[bool, str]:
    """检查文件访问权限"""
    return sandbox.is_allowed_path(path)


def check_command_safety(command: str) -> Tuple[bool, str]:
    """检查命令安全性"""
    return command_filter.is_safe_command(command)


def get_security_status() -> Dict[str, Any]:
    """获取安全状态摘要"""
    from config.settings import (
        SECURITY_ENABLED, PERMISSION_LEVEL, BLOCKED_PATHS, AUDIT_LOG_ENABLED, AUDIT_LOG_PATH
    )
    return {
        'enabled': SECURITY_ENABLED,
        'permission_level': PERMISSION_LEVEL,
        'sandbox_dirs': sandbox.allowed_dirs,
        'blocked_paths': BLOCKED_PATHS,
        'audit_log_enabled': AUDIT_LOG_ENABLED,
        'audit_log_path': AUDIT_LOG_PATH,
    }
