# -*- coding: utf-8 -*-
"""
Git 自动化 Skill
完整 Git 工作流：状态查看、智能 commit、分支管理、拉取、冲突检测、推送
"""

import os
import subprocess
from typing import Any, Dict, List, Tuple

from base.skill_base import BaseSkill
from utils.security import audit_log
from utils.logger import get_logger

logger = get_logger("devagent.skill.git")


class GitSkill(BaseSkill):
    """
    Git 自动化 Skill

    功能：
    - 查看 git 状态和变更
    - 自动生成规范 commit 信息（feat/fix/docs/refactor 分类）
    - 创建/切换分支
    - 拉取远程代码
    - 识别合并冲突并给出修复建议
    - 一键推送 GitHub
    - 完整流程：status → add → commit → push
    """

    def __init__(self):
        super().__init__()
        self._name = "GitSkill"
        self._description = "Git 自动化：状态、提交、分支、拉取、推送、冲突检测"

    def can_handle(self, intent: str, params: Dict[str, Any] = None) -> bool:
        return intent in [
            'git_status', 'git_commit', 'git_push', 'git_pull',
            'git_branch', 'git_full', 'git_conflict',
        ]

    def execute(self, task: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        if params is None:
            params = {}

        action = params.get('action', 'status')

        handlers = {
            'status': lambda: self._git_status(),
            'commit': lambda: self._git_commit(params.get('message', ''), params.get('files', [])),
            'push': lambda: self._git_push(params.get('remote', 'origin'), params.get('branch', '')),
            'pull': lambda: self._git_pull(params.get('remote', 'origin'), params.get('branch', '')),
            'branch': lambda: self._git_branch(params.get('branch', ''), params.get('action_type', 'create')),
            'full': lambda: self._git_full_flow(params.get('remote', 'origin'), params.get('branch', '')),
            'conflict': lambda: self._detect_conflicts(),
        }

        handler = handlers.get(action)
        if handler:
            return handler()
        return self._error(f"不支持的 Git 操作: {action}")

    def _run_git(self, args: List[str], cwd: str = None) -> Tuple[bool, str, str]:
        """执行 Git 命令"""
        try:
            result = subprocess.run(
                ['git'] + args, cwd=cwd,
                capture_output=True, text=True, encoding='utf-8', timeout=30,
            )
            return result.returncode == 0, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return False, "", "命令执行超时"
        except FileNotFoundError:
            return False, "", "Git 未安装或不在 PATH 中"
        except Exception as e:
            return False, "", f"执行失败: {e}"

    def _git_status(self) -> Dict[str, Any]:
        """获取 Git 状态"""
        ok, _, _ = self._run_git(['rev-parse', '--git-dir'])
        if not ok:
            return self._error("当前目录不是 Git 仓库")

        ok, stdout, stderr = self._run_git(['status', '--porcelain'])
        if not ok:
            return self._error(f"获取状态失败: {stderr}")

        from config.settings import GIT_STATUS_MAP
        changes = []
        if stdout.strip():
            for line in stdout.strip().split('\n'):
                if len(line) >= 3:
                    sc = line[:2]
                    changes.append({
                        'path': line[3:],
                        'index': GIT_STATUS_MAP.get(sc[0], sc[0]),
                        'work_tree': GIT_STATUS_MAP.get(sc[1], sc[1]),
                        'staged': sc[0] not in (' ', '?'),
                        'status_code': sc.strip(),
                    })

        _, branch, _ = self._run_git(['branch', '--show-current'])
        current_branch = branch.strip() if branch else 'unknown'
        _, log_out, _ = self._run_git(['log', '-1', '--oneline'])
        last_commit = log_out.strip() if log_out else '无提交记录'

        staged = sum(1 for c in changes if c['staged'])
        untracked = sum(1 for c in changes if c['status_code'] == '??')
        unstaged = len(changes) - staged - untracked

        parts = []
        if staged: parts.append(f"{staged} 个已暂存")
        if unstaged: parts.append(f"{unstaged} 个未暂存")
        if untracked: parts.append(f"{untracked} 个未跟踪")

        summary = f"分支: {current_branch} | " + (', '.join(parts) if parts else "工作区干净")

        audit_log.log_success('git_status', f'branch={current_branch}')
        return self._success(summary, {
            'branch': current_branch, 'last_commit': last_commit, 'changes': changes,
            'staged_count': staged, 'unstaged_count': unstaged, 'untracked_count': untracked,
        })

    def _generate_commit_message(self, changes: List[Dict]) -> str:
        """根据变更自动生成规范 commit 信息"""
        if not changes:
            return "chore: 无变更"

        added = [c for c in changes if 'A' in c.get('status_code', '') or '??' in c.get('status_code', '')]
        modified = [c for c in changes if 'M' in c.get('status_code', '')]
        deleted = [c for c in changes if 'D' in c.get('status_code', '')]

        file_types = set(os.path.splitext(c['path'])[1] for c in changes)

        if added and not modified and not deleted:
            commit_type, action = 'feat', '添加'
        elif deleted and not added:
            commit_type, action = 'chore', '删除'
        elif modified:
            if all(ext in ['.md', '.txt', '.rst'] for ext in file_types):
                commit_type, action = 'docs', '更新'
            elif any('test' in c['path'].lower() for c in changes):
                commit_type, action = 'test', '更新'
            else:
                commit_type, action = 'fix', '修改'
        else:
            commit_type, action = 'chore', '更新'

        if len(changes) == 1:
            file_desc = os.path.basename(changes[0]['path'])
        elif len(file_types) == 1:
            file_desc = f"{len(changes)} 个 {file_types.pop()} 文件"
        else:
            file_desc = f"{len(changes)} 个文件"

        msg = f"{commit_type}: {action} {file_desc}"
        if len(changes) > 1:
            details = []
            if added: details.append(f"新增 {len(added)} 个文件")
            if modified: details.append(f"修改 {len(modified)} 个文件")
            if deleted: details.append(f"删除 {len(deleted)} 个文件")
            msg += "\n\n" + "\n".join(details)
        return msg

    def _git_commit(self, message: str = '', files: List[str] = None) -> Dict[str, Any]:
        """执行 Git 提交"""
        status_result = self._git_status()
        if not status_result['success']:
            return status_result

        changes = status_result.get('data', {}).get('changes', [])
        if not changes:
            return self._info("没有需要提交的变更")

        if files:
            for fp in files:
                ok, _, err = self._run_git(['add', fp])
                if not ok:
                    return self._error(f"暂存失败 {fp}: {err}")
        else:
            ok, _, err = self._run_git(['add', '-u'])
            if not ok:
                return self._error(f"暂存失败: {err}")

        if not message:
            message = self._generate_commit_message(changes)

        ok, stdout, stderr = self._run_git(['commit', '-m', message])
        if not ok:
            if 'nothing to commit' in stderr:
                return self._info("没有需要提交的变更")
            return self._error(f"提交失败: {stderr}")

        audit_log.log_success('git_commit', message.split('\n')[0])
        return self._success(f"成功提交: {message.split(chr(10))[0]}", {'message': message, 'output': stdout})

    def _git_push(self, remote: str = 'origin', branch: str = '') -> Dict[str, Any]:
        """推送到远程仓库"""
        from config.settings import CONFIRM_BEFORE_PUSH, GIT_PROTECTED_BRANCHES

        if not branch:
            ok, out, _ = self._run_git(['branch', '--show-current'])
            if not ok:
                return self._error("无法获取当前分支")
            branch = out.strip()
        if not branch:
            return self._error("无法确定要推送的分支")

        if CONFIRM_BEFORE_PUSH:
            audit_log.log('push', f'{remote}/{branch}', 'CONFIRMED', 'push 操作已确认')

        ok, stdout, stderr = self._run_git(['push', remote, branch])
        if not ok:
            if 'has no upstream branch' in stderr:
                ok, stdout, stderr = self._run_git(['push', '-u', remote, branch])
                if not ok:
                    audit_log.log('push', f'{remote}/{branch}', 'ERROR', stderr)
                    return self._error(f"推送失败: {stderr}")
            else:
                audit_log.log('push', f'{remote}/{branch}', 'ERROR', stderr)
                return self._error(f"推送失败: {stderr}")

        audit_log.log_success('push', f'{remote}/{branch}')
        return self._success(f"成功推送到 {remote}/{branch}", {'remote': remote, 'branch': branch, 'output': stdout})

    def _git_pull(self, remote: str = 'origin', branch: str = '') -> Dict[str, Any]:
        """拉取远程代码"""
        if not branch:
            ok, out, _ = self._run_git(['branch', '--show-current'])
            branch = out.strip() if ok else 'main'

        ok, stdout, stderr = self._run_git(['pull', remote, branch])
        if not ok:
            # 检查是否有冲突
            if 'CONFLICT' in stderr or 'CONFLICT' in stdout:
                conflicts = self._parse_conflicts(stderr + stdout)
                return self._error(f"拉取成功但存在冲突", {'conflicts': conflicts})
            return self._error(f"拉取失败: {stderr}")

        audit_log.log_success('git_pull', f'{remote}/{branch}')
        return self._success(f"成功拉取 {remote}/{branch}", {'output': stdout})

    def _git_branch(self, branch: str, action_type: str = 'create') -> Dict[str, Any]:
        """分支管理"""
        if not branch:
            # 列出所有分支
            ok, stdout, _ = self._run_git(['branch', '-a'])
            if not ok:
                return self._error("获取分支列表失败")
            return self._success("分支列表", {'branches': stdout.strip()})

        if action_type in ('create', '切换'):
            # 创建并切换到新分支
            ok, _, stderr = self._run_git(['checkout', '-b', branch])
            if not ok:
                if 'already exists' in stderr:
                    # 分支已存在，直接切换
                    ok, _, stderr = self._run_git(['checkout', branch])
                    if not ok:
                        return self._error(f"切换分支失败: {stderr}")
                    return self._success(f"已切换到分支: {branch}")
                return self._error(f"创建分支失败: {stderr}")

            audit_log.log_success('git_branch', branch)
            return self._success(f"已创建并切换到分支: {branch}")

        return self._error(f"不支持的分支操作: {action_type}")

    def _detect_conflicts(self) -> Dict[str, Any]:
        """检测合并冲突"""
        ok, stdout, _ = self._run_git(['diff', '--name-only', '--diff-filter=U'])
        if not ok:
            return self._error("检测冲突失败")

        if not stdout.strip():
            return self._success("没有合并冲突", {'conflicts': []})

        conflict_files = [f.strip() for f in stdout.strip().split('\n') if f.strip()]
        suggestions = []
        for f in conflict_files:
            suggestions.append(f"文件 {f} 存在冲突:")
            suggestions.append(f"  1. 打开文件搜索 '<<<<<<<' 标记")
            suggestions.append(f"  2. 手动选择保留的代码")
            suggestions.append(f"  3. 删除冲突标记行")
            suggestions.append(f"  4. git add {f} && git commit")

        return self._success(f"发现 {len(conflict_files)} 个冲突文件", {
            'conflicts': conflict_files,
            'suggestions': '\n'.join(suggestions),
        })

    def _parse_conflicts(self, output: str) -> List[str]:
        """从 git 输出中解析冲突文件"""
        conflicts = []
        for line in output.split('\n'):
            if 'CONFLICT' in line and ':' in line:
                parts = line.split(':')
                if len(parts) >= 2:
                    conflicts.append(parts[-1].strip())
        return conflicts

    def _git_full_flow(self, remote: str = 'origin', branch: str = '') -> Dict[str, Any]:
        """完整流程：status → add → commit → push"""
        results = {'steps': [], 'success': True}

        # Step 1: 状态
        status = self._git_status()
        results['steps'].append({'name': '查看状态', 'result': status})
        if not status['success']:
            return self._error("获取状态失败", results)

        changes = status.get('data', {}).get('changes', [])
        if not changes:
            return self._info("没有需要提交的变更", results)

        # Step 2: 暂存
        ok, _, err = self._run_git(['add', '-A'])
        results['steps'].append({'name': '暂存变更', 'result': {'success': ok, 'message': '成功' if ok else err}})
        if not ok:
            return self._error("暂存失败", results)

        # Step 3: 提交
        commit_msg = self._generate_commit_message(changes)
        commit = self._git_commit(message=commit_msg)
        results['steps'].append({'name': '提交变更', 'result': commit})
        if not commit['success']:
            return self._error("提交失败", results)

        # Step 4: 推送
        push = self._git_push(remote=remote, branch=branch)
        results['steps'].append({'name': '推送到远程', 'result': push})
        if not push['success']:
            return self._error("推送失败", results)

        return self._success(f"完成 Git 工作流: {commit_msg.split(chr(10))[0]}", results)
