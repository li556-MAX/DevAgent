# -*- coding: utf-8 -*-
"""
终端命令 Skill
提供 Shell/CMD 命令执行功能
"""

import os
import subprocess
import sys
from typing import Any, Dict, List, Optional

from .base_skill import BaseSkill
from config import COMMAND_TIMEOUT, SHELL_TYPES


class TerminalSkill(BaseSkill):
    """
    终端命令 Skill

    功能：
    - 执行 shell/cmd 终端命令
    - 捕获 stdout/stderr 输出
    - 支持超时控制
    - 支持指定工作目录
    """

    def __init__(self):
        super().__init__()
        self._name = "TerminalSkill"
        self._description = "终端命令技能：执行 Shell/CMD 命令"
        # 根据操作系统确定默认 Shell
        self._shell_type = SHELL_TYPES.get(sys.platform, '/bin/bash')

    def can_handle(self, intent: str, params: Dict[str, Any] = None) -> bool:
        """
        判断是否为终端命令意图

        Args:
            intent: 用户意图
            params: 参数

        Returns:
            bool: 是否为终端命令相关意图
        """
        return intent == 'terminal'

    def execute(self, task: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        执行终端命令

        Args:
            task: 原始任务描述
            params: 任务参数，包含：
                - command: 要执行的命令
                - cwd: 工作目录（可选）
                - timeout: 超时时间（可选，默认使用配置值）

        Returns:
            Dict: 执行结果
        """
        if params is None:
            params = {}

        command = params.get('command', '')
        if not command:
            return self._error("未指定要执行的命令")

        cwd = params.get('cwd', None)
        timeout = params.get('timeout', COMMAND_TIMEOUT)

        return self._execute_command(command, cwd=cwd, timeout=timeout)

    def _execute_command(self, command: str, cwd: str = None, timeout: int = None) -> Dict[str, Any]:
        """
        执行单个命令

        Args:
            command: 命令字符串
            cwd: 工作目录
            timeout: 超时时间

        Returns:
            Dict: 执行结果
        """
        if timeout is None:
            timeout = COMMAND_TIMEOUT

        # 处理工作目录
        if cwd and not os.path.isabs(cwd):
            cwd = os.path.abspath(cwd)

        # 验证工作目录
        if cwd and not os.path.isdir(cwd):
            return self._error(f"工作目录不存在: {cwd}")

        try:
            # 根据操作系统选择执行方式
            if sys.platform == 'win32':
                # Windows 使用 cmd
                shell_cmd = ['cmd', '/c', command]
            else:
                # Linux/Mac 使用 bash
                shell_cmd = ['bash', '-c', command]

            # 执行命令
            result = subprocess.run(
                shell_cmd,
                cwd=cwd,
                capture_output=True,
                text=True,
                encoding='utf-8',
                timeout=timeout
            )

            # 构建结果
            stdout = result.stdout.strip() if result.stdout else ''
            stderr = result.stderr.strip() if result.stderr else ''
            return_code = result.returncode

            # 判断执行是否成功
            if return_code == 0:
                message = f"命令执行成功: {command}"
                if stdout:
                    message += f"\n\n📤 输出:\n{stdout}"
                return self._success(
                    message,
                    {
                        'command': command,
                        'stdout': stdout,
                        'stderr': stderr,
                        'return_code': return_code,
                    }
                )
            else:
                message = f"命令执行失败 (返回码: {return_code}): {command}"
                if stderr:
                    message += f"\n\n❌ 错误:\n{stderr}"
                if stdout:
                    message += f"\n\n📤 输出:\n{stdout}"
                return self._error(
                    message,
                    {
                        'command': command,
                        'stdout': stdout,
                        'stderr': stderr,
                        'return_code': return_code,
                    }
                )

        except subprocess.TimeoutExpired:
            return self._error(
                f"命令执行超时 ({timeout}秒): {command}",
                {'command': command, 'timeout': timeout}
            )
        except FileNotFoundError:
            return self._error(
                f"命令未找到: {command}",
                {'command': command}
            )
        except Exception as e:
            return self._error(
                f"执行命令时发生错误: {str(e)}",
                {'command': command, 'error': str(e)}
            )

    def execute_multiple(self, commands: List[str], cwd: str = None, timeout: int = None) -> Dict[str, Any]:
        """
        执行多个命令（顺序执行）

        Args:
            commands: 命令列表
            cwd: 工作目录
            timeout: 每个命令的超时时间

        Returns:
            Dict: 所有命令的执行结果
        """
        results = []
        all_success = True

        for command in commands:
            result = self._execute_command(command, cwd=cwd, timeout=timeout)
            results.append({
                'command': command,
                'result': result
            })

            if not result['success']:
                all_success = False
                # 如果某个命令失败，可以选择继续或停止
                # 这里选择继续执行后续命令

        # 构建摘要
        success_count = sum(1 for r in results if r['result']['success'])
        total_count = len(results)

        if all_success:
            message = f"所有 {total_count} 个命令执行成功"
        else:
            message = f"{success_count}/{total_count} 个命令执行成功"

        return {
            'success': all_success,
            'message': message,
            'data': {
                'results': results,
                'success_count': success_count,
                'total_count': total_count,
            }
        }

    def get_system_info(self) -> Dict[str, Any]:
        """
        获取系统信息

        Returns:
            Dict: 系统信息
        """
        info = {
            'platform': sys.platform,
            'python_version': sys.version,
            'cwd': os.getcwd(),
            'shell': self._shell_type,
        }

        # 获取操作系统信息
        if sys.platform == 'win32':
            info['os'] = 'Windows'
            # 获取 Windows 版本
            success, stdout, _ = self._execute_command('ver')
            if success:
                info['os_version'] = stdout.get('data', {}).get('stdout', '')
        elif sys.platform == 'darwin':
            info['os'] = 'macOS'
            success, stdout, _ = self._execute_command('sw_vers -productVersion')
            if success:
                info['os_version'] = stdout.get('data', {}).get('stdout', '')
        else:
            info['os'] = 'Linux'
            success, stdout, _ = self._execute_command('uname -r')
            if success:
                info['os_version'] = stdout.get('data', {}).get('stdout', '')

        return info
