# -*- coding: utf-8 -*-
"""
Git 操作 Skill
提供 Git 状态查看、自动生成 commit 信息、提交、推送等功能
"""

import os
import re
import subprocess
from typing import Any, Dict, List, Optional, Tuple

from .base_skill import BaseSkill
from config import GIT_COMMIT_TYPES, GIT_STATUS_MAP


class GitSkill(BaseSkill):
    """
    Git 操作 Skill

    功能：
    - 查看 git 状态和变更
    - 自动生成规范的 commit 信息
    - 执行 git add / commit / push 操作
    - 完整的提交推送流程
    """

    def __init__(self):
        super().__init__()
        self._name = "GitSkill"
        self._description = "Git 操作技能：状态查看、自动提交、推送"

    def can_handle(self, intent: str, params: Dict[str, Any] = None) -> bool:
        """
        判断是否为 Git 操作意图

        Args:
            intent: 用户意图
            params: 参数

        Returns:
            bool: 是否为 Git 相关意图
        """
        git_intents = ['git_status', 'git_commit', 'git_push', 'git_full']
        return intent in git_intents

    def execute(self, task: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        执行 Git 操作任务

        Args:
            task: 原始任务描述
            params: 任务参数，包含：
                - action: 操作类型 (status/commit/push/full)
                - message: 自定义 commit 信息（可选）
                - files: 要操作的文件列表（可选，默认全部）
                - remote: 远程仓库名（默认 origin）
                - branch: 分支名（默认当前分支）

        Returns:
            Dict: 执行结果
        """
        if params is None:
            params = {}

        action = params.get('action', '')

        # 根据操作类型分发执行
        if action == 'status':
            return self._git_status()
        elif action == 'commit':
            return self._git_commit(
                message=params.get('message', ''),
                files=params.get('files', [])
            )
        elif action == 'push':
            return self._git_push(
                remote=params.get('remote', 'origin'),
                branch=params.get('branch', '')
            )
        elif action == 'full':
            return self._git_full_flow(
                remote=params.get('remote', 'origin'),
                branch=params.get('branch', '')
            )
        else:
            return self._error(f"不支持的 Git 操作类型: {action}")

    def _run_git_command(self, args: List[str], cwd: str = None) -> Tuple[bool, str, str]:
        """
        执行 Git 命令

        Args:
            args: Git 命令参数列表
            cwd: 工作目录

        Returns:
            Tuple: (是否成功, stdout, stderr)
        """
        try:
            # 构建完整命令
            cmd = ['git'] + args

            # 执行命令
            result = subprocess.run(
                cmd,
                cwd=cwd,
                capture_output=True,
                text=True,
                encoding='utf-8',
                timeout=30
            )

            return result.returncode == 0, result.stdout, result.stderr

        except subprocess.TimeoutExpired:
            return False, "", "命令执行超时"
        except FileNotFoundError:
            return False, "", "Git 未安装或不在 PATH 中"
        except Exception as e:
            return False, "", f"执行 Git 命令失败: {str(e)}"

    def _git_status(self) -> Dict[str, Any]:
        """
        获取 Git 状态

        Returns:
            Dict: 包含变更信息的结果
        """
        # 检查是否在 git 仓库中
        success, stdout, stderr = self._run_git_command(['rev-parse', '--git-dir'])
        if not success:
            return self._error("当前目录不是 Git 仓库")

        # 获取详细状态
        success, stdout, stderr = self._run_git_command(['status', '--porcelain'])
        if not success:
            return self._error(f"获取 Git 状态失败: {stderr}")

        # 解析状态输出
        changes = []
        if stdout.strip():
            for line in stdout.strip().split('\n'):
                if len(line) >= 3:
                    status_code = line[:2]
                    file_path = line[3:]

                    # 解析状态
                    index_status = status_code[0]
                    work_tree_status = status_code[1]

                    change_info = {
                        'path': file_path,
                        'index': GIT_STATUS_MAP.get(index_status, index_status),
                        'work_tree': GIT_STATUS_MAP.get(work_tree_status, work_tree_status),
                        'staged': index_status != ' ' and index_status != '?',
                        'status_code': status_code.strip(),
                    }
                    changes.append(change_info)

        # 获取当前分支
        success, branch, _ = self._run_git_command(['branch', '--show-current'])
        current_branch = branch.strip() if success else 'unknown'

        # 获取最新 commit
        success, log_output, _ = self._run_git_command(['log', '-1', '--oneline'])
        last_commit = log_output.strip() if success else '无提交记录'

        # 构建摘要
        staged_count = sum(1 for c in changes if c['staged'])
        unstaged_count = len(changes) - staged_count
        untracked_count = sum(1 for c in changes if c['status_code'] == '??')

        summary_parts = []
        if staged_count:
            summary_parts.append(f"{staged_count} 个已暂存")
        if unstaged_count - untracked_count > 0:
            summary_parts.append(f"{unstaged_count - untracked_count} 个未暂存")
        if untracked_count:
            summary_parts.append(f"{untracked_count} 个未跟踪")

        summary = f"分支: {current_branch} | " + (', '.join(summary_parts) if summary_parts else "工作区干净")

        return self._success(
            summary,
            {
                'branch': current_branch,
                'last_commit': last_commit,
                'changes': changes,
                'staged_count': staged_count,
                'unstaged_count': unstaged_count - untracked_count,
                'untracked_count': untracked_count,
            }
        )

    def _generate_commit_message(self, changes: List[Dict]) -> str:
        """
        根据变更自动生成规范的 commit 信息

        Args:
            changes: 变更文件列表

        Returns:
            str: 生成的 commit 信息
        """
        if not changes:
            return "chore: 无变更"

        # 统计变更类型
        added = [c for c in changes if 'A' in c.get('status_code', '') or '??' in c.get('status_code', '')]
        modified = [c for c in changes if 'M' in c.get('status_code', '')]
        deleted = [c for c in changes if 'D' in c.get('status_code', '')]

        # 分析文件类型
        file_types = set()
        for change in changes:
            ext = os.path.splitext(change['path'])[1]
            file_types.add(ext)

        # 确定 commit 类型
        if added and not modified and not deleted:
            commit_type = 'feat'
            action = '添加'
        elif deleted and not added:
            commit_type = 'chore'
            action = '删除'
        elif modified:
            # 检查是否是文档更新
            if all(ext in ['.md', '.txt', '.rst'] for ext in file_types):
                commit_type = 'docs'
                action = '更新'
            # 检查是否是测试文件
            elif any('test' in c['path'].lower() for c in changes):
                commit_type = 'test'
                action = '更新'
            else:
                commit_type = 'fix'
                action = '修改'
        else:
            commit_type = 'chore'
            action = '更新'

        # 构建文件描述
        if len(changes) == 1:
            # 单个文件，使用文件名
            file_desc = os.path.basename(changes[0]['path'])
        elif len(file_types) == 1:
            # 同类型文件
            ext = file_types.pop()
            file_desc = f"{len(changes)} 个 {ext} 文件"
        else:
            # 多类型文件
            file_desc = f"{len(changes)} 个文件"

        # 生成 commit 信息
        commit_message = f"{commit_type}: {action} {file_desc}"

        # 添加详细信息（如果变更较多）
        if len(changes) > 1:
            details = []
            if added:
                details.append(f"新增 {len(added)} 个文件")
            if modified:
                details.append(f"修改 {len(modified)} 个文件")
            if deleted:
                details.append(f"删除 {len(deleted)} 个文件")
            commit_message += "\n\n" + "\n".join(details)

        return commit_message

    def _git_commit(self, message: str = '', files: List[str] = None) -> Dict[str, Any]:
        """
        执行 Git 提交

        Args:
            message: commit 信息（为空则自动生成）
            files: 要提交的文件列表（为空则提交所有变更）

        Returns:
            Dict: 提交结果
        """
        # 先获取状态
        status_result = self._git_status()
        if not status_result['success']:
            return status_result

        changes = status_result.get('data', {}).get('changes', [])
        if not changes:
            return self._info("没有需要提交的变更")

        # 暂存文件
        if files:
            # 暂存指定文件
            for file_path in files:
                success, _, stderr = self._run_git_command(['add', file_path])
                if not success:
                    return self._error(f"暂存文件失败 {file_path}: {stderr}")
        else:
            # 暂存所有变更（不包括未跟踪文件，除非明确指定）
            success, _, stderr = self._run_git_command(['add', '-u'])
            if not success:
                return self._error(f"暂存文件失败: {stderr}")

        # 生成 commit 信息
        if not message:
            message = self._generate_commit_message(changes)

        # 执行提交
        success, stdout, stderr = self._run_git_command(['commit', '-m', message])
        if not success:
            # 检查是否是因为没有变更
            if 'nothing to commit' in stderr:
                return self._info("没有需要提交的变更")
            return self._error(f"提交失败: {stderr}")

        return self._success(
            f"成功提交: {message.split(chr(10))[0]}",
            {'message': message, 'output': stdout}
        )

    def _git_push(self, remote: str = 'origin', branch: str = '') -> Dict[str, Any]:
        """
        推送到远程仓库

        Args:
            remote: 远程仓库名
            branch: 分支名（为空则使用当前分支）

        Returns:
            Dict: 推送结果
        """
        # 获取当前分支（如果未指定）
        if not branch:
            success, stdout, _ = self._run_git_command(['branch', '--show-current'])
            if not success:
                return self._error("无法获取当前分支")
            branch = stdout.strip()

        if not branch:
            return self._error("无法确定要推送的分支")

        # 执行推送
        success, stdout, stderr = self._run_git_command(['push', remote, branch])
        if not success:
            # 检查是否需要设置上游分支
            if 'has no upstream branch' in stderr:
                # 尝试设置上游分支并推送
                success, stdout, stderr = self._run_git_command(
                    ['push', '-u', remote, branch]
                )
                if not success:
                    return self._error(f"推送失败: {stderr}")
            else:
                return self._error(f"推送失败: {stderr}")

        return self._success(
            f"成功推送到 {remote}/{branch}",
            {'remote': remote, 'branch': branch, 'output': stdout}
        )

    def _git_full_flow(self, remote: str = 'origin', branch: str = '') -> Dict[str, Any]:
        """
        完整的 Git 提交流程：状态查看 -> 自动生成 commit -> 提交 -> 推送

        Args:
            remote: 远程仓库名
            branch: 分支名

        Returns:
            Dict: 完整流程执行结果
        """
        results = {
            'steps': [],
            'success': True,
        }

        # 步骤1：查看状态
        status_result = self._git_status()
        results['steps'].append({
            'name': '查看状态',
            'result': status_result
        })

        if not status_result['success']:
            results['success'] = False
            return self._error("获取 Git 状态失败", results)

        changes = status_result.get('data', {}).get('changes', [])
        if not changes:
            return self._info("没有需要提交的变更", results)

        # 步骤2：暂存所有变更
        add_success, _, add_stderr = self._run_git_command(['add', '-A'])
        results['steps'].append({
            'name': '暂存变更',
            'result': {
                'success': add_success,
                'message': '暂存成功' if add_success else f'暂存失败: {add_stderr}'
            }
        })

        if not add_success:
            results['success'] = False
            return self._error("暂存文件失败", results)

        # 步骤3：自动生成 commit 信息并提交
        commit_message = self._generate_commit_message(changes)
        commit_result = self._git_commit(message=commit_message)
        results['steps'].append({
            'name': '提交变更',
            'result': commit_result
        })

        if not commit_result['success']:
            results['success'] = False
            return self._error("提交失败", results)

        # 步骤4：推送到远程
        push_result = self._git_push(remote=remote, branch=branch)
        results['steps'].append({
            'name': '推送到远程',
            'result': push_result
        })

        if not push_result['success']:
            results['success'] = False
            return self._error("推送失败", results)

        # 构建成功摘要
        summary = f"完成 Git 工作流: {commit_message.split(chr(10))[0]}"
        return self._success(summary, results)
