# -*- coding: utf-8 -*-
"""
终端命令 Skill
执行 Shell/CMD 命令、依赖安装、环境检测、高危命令拦截
"""

import os
import sys
import subprocess
from typing import Any, Dict, List

from base.skill_base import BaseSkill
from utils.security import check_command_safety, audit_log
from utils.logger import get_logger

logger = get_logger("devagent.skill.cmd")


class CmdSkill(BaseSkill):
    """
    终端命令 Skill

    功能：
    - 执行 Shell/CMD 命令
    - 自动检测缺失 pip 依赖并安装
    - 检测 Git/Python 环境
    - 高危命令拦截
    - 多段命令串行执行
    """

    def __init__(self):
        super().__init__()
        self._name = "CmdSkill"
        self._description = "终端命令：执行命令、安装依赖、环境检测"
        self._shell = 'cmd.exe' if sys.platform == 'win32' else '/bin/bash'

    def can_handle(self, intent: str, params: Dict[str, Any] = None) -> bool:
        return intent in ['cmd_execute', 'cmd_install', 'cmd_env']

    def execute(self, task: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        if params is None:
            params = {}

        action = params.get('action', 'execute')

        if action == 'execute':
            return self._execute_command(params.get('command', ''))
        elif action == 'install':
            return self._install_package(params.get('package', ''))
        elif action == 'env':
            return self._check_environment()
        else:
            return self._error(f"不支持的操作: {action}")

    def _execute_command(self, command: str, cwd: str = None, timeout: int = None) -> Dict[str, Any]:
        """
        执行终端命令

        Args:
            command: 命令字符串
            cwd: 工作目录
            timeout: 超时时间

        Returns:
            Dict: 执行结果
        """
        from config.settings import COMMAND_TIMEOUT

        if not command:
            return self._error("未指定要执行的命令")

        if timeout is None:
            timeout = COMMAND_TIMEOUT

        # 安全检查
        is_safe, reason = check_command_safety(command)
        if not is_safe:
            audit_log.log_block('execute', command, reason)
            return self._error(f"安全拦截: {reason}")

        if cwd and not os.path.isabs(cwd):
            cwd = os.path.abspath(cwd)
        if cwd and not os.path.isdir(cwd):
            return self._error(f"工作目录不存在: {cwd}")

        try:
            if sys.platform == 'win32':
                shell_cmd = ['cmd', '/c', command]
            else:
                shell_cmd = ['bash', '-c', command]

            result = subprocess.run(
                shell_cmd, cwd=cwd, capture_output=True,
                text=True, encoding='utf-8', timeout=timeout,
            )

            stdout = result.stdout.strip() if result.stdout else ''
            stderr = result.stderr.strip() if result.stderr else ''
            rc = result.returncode

            if rc == 0:
                msg = f"命令执行成功: {command}"
                if stdout:
                    msg += f"\n\n输出:\n{stdout}"
                audit_log.log_success('execute', command, f'rc={rc}')
                return self._success(msg, {
                    'command': command, 'stdout': stdout, 'stderr': stderr, 'return_code': rc,
                })
            else:
                msg = f"命令执行失败 (返回码: {rc}): {command}"
                if stderr:
                    msg += f"\n\n错误:\n{stderr}"
                if stdout:
                    msg += f"\n\n输出:\n{stdout}"
                audit_log.log('execute', command, 'ERROR', f'rc={rc}')
                return self._error(msg, {
                    'command': command, 'stdout': stdout, 'stderr': stderr, 'return_code': rc,
                })

        except subprocess.TimeoutExpired:
            return self._error(f"命令执行超时 ({timeout}秒): {command}")
        except FileNotFoundError:
            return self._error(f"命令未找到: {command}")
        except Exception as e:
            return self._error(f"执行出错: {str(e)}")

    def execute_multiple(self, commands: List[str], cwd: str = None, timeout: int = None) -> Dict[str, Any]:
        """串行执行多个命令"""
        results = []
        all_ok = True

        for cmd in commands:
            result = self._execute_command(cmd, cwd=cwd, timeout=timeout)
            results.append({'command': cmd, 'result': result})
            if not result['success']:
                all_ok = False

        ok_count = sum(1 for r in results if r['result']['success'])
        msg = f"全部 {len(results)} 个命令成功" if all_ok else f"{ok_count}/{len(results)} 个命令成功"
        return {'success': all_ok, 'message': msg, 'data': {'results': results}}

    def _install_package(self, package: str) -> Dict[str, Any]:
        """安装 pip 包"""
        if not package:
            return self._error("未指定包名")

        logger.info(f"安装依赖: {package}")
        return self._execute_command(f"pip install {package}", timeout=120)

    def _check_environment(self) -> Dict[str, Any]:
        """检测开发环境"""
        checks = []

        # Python 版本
        py_ver = sys.version
        checks.append(f"Python: {py_ver}")

        # Git 版本
        ok, stdout, _ = self._run_cmd('git --version')
        if ok:
            checks.append(f"Git: {stdout.strip()}")
        else:
            checks.append("Git: 未安装")

        # pip 版本
        ok, stdout, _ = self._run_cmd('pip --version')
        if ok:
            checks.append(f"pip: {stdout.strip().split(' ')[1] if ' ' in stdout else stdout.strip()}")
        else:
            checks.append("pip: 未安装")

        # 当前平台
        checks.append(f"平台: {sys.platform}")
        checks.append(f"工作目录: {os.getcwd()}")

        msg = "环境检测结果:\n" + '\n'.join(f"  {c}" for c in checks)
        return self._success(msg, {'checks': checks})

    def _run_cmd(self, command: str) -> tuple:
        """快速运行命令（不经过安全检查，内部使用）"""
        try:
            if sys.platform == 'win32':
                r = subprocess.run(['cmd', '/c', command], capture_output=True, text=True, timeout=10)
            else:
                r = subprocess.run(['bash', '-c', command], capture_output=True, text=True, timeout=10)
            return r.returncode == 0, r.stdout, r.stderr
        except Exception:
            return False, '', ''
