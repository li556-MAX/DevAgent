# -*- coding: utf-8 -*-
"""
文件操作 Skill
提供文件读取、创建、修改、批量检索、全局替换、目录创建等功能
"""

import os
import glob
from typing import Any, Dict, List

from base.skill_base import BaseSkill
from utils.security import check_file_access, audit_log
from utils.file_helper import FileHelper
from utils.logger import get_logger

logger = get_logger("devagent.skill.file")


class FileSkill(BaseSkill):
    """
    文件操作 Skill

    功能：
    - 读取/创建/修改文件
    - 批量按后缀检索
    - 全局关键词搜索
    - 全局替换
    - 一键生成 Python 项目目录
    """

    def __init__(self):
        super().__init__()
        self._name = "FileSkill"
        self._description = "文件操作：读取、创建、修改、搜索、批量检索"

    def can_handle(self, intent: str, params: Dict[str, Any] = None) -> bool:
        return intent in [
            'file_read', 'file_create', 'file_modify',
            'file_list', 'file_search',
        ]

    def execute(self, task: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        if params is None:
            params = {}

        action = params.get('action', 'read')

        if action == 'read':
            return self._read_file(params.get('file_path', ''))
        elif action == 'create':
            return self._create_file(params.get('file_path', ''), params.get('content', ''))
        elif action == 'modify':
            return self._modify_file(
                params.get('file_path', ''),
                params.get('old_content', ''),
                params.get('new_content', ''),
            )
        elif action == 'list':
            return self._list_files(params.get('pattern', '*'), params.get('directory', '.'))
        elif action == 'search':
            return self._search_files(
                params.get('keyword', ''),
                params.get('directory', '.'),
                params.get('pattern', '*.py'),
            )
        else:
            return self._error(f"不支持的文件操作: {action}")

    def _read_file(self, file_path: str) -> Dict[str, Any]:
        """读取文件内容"""
        if not file_path:
            return self._error("未指定文件路径")

        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        # 安全检查
        allowed, reason = check_file_access(file_path)
        if not allowed:
            audit_log.log_block('read', file_path, reason)
            return self._error(f"安全拦截: {reason}")

        success, content = FileHelper.read_file(file_path)
        if not success:
            audit_log.log('read', file_path, 'ERROR', content)
            return self._error(content)

        # 添加行号
        lines = content.split('\n')
        from config.settings import MAX_FILE_LINES
        if len(lines) > MAX_FILE_LINES:
            return self._warning(f"文件行数超限 ({len(lines)} > {MAX_FILE_LINES})，仅显示前 {MAX_FILE_LINES} 行")

        numbered = '\n'.join(f"{i:4d} | {line}" for i, line in enumerate(lines[:MAX_FILE_LINES], 1))

        audit_log.log_success('read', file_path)
        return self._success(f"成功读取: {file_path}", {
            'content': numbered,
            'info': {'path': file_path, 'lines': len(lines), 'size': os.path.getsize(file_path)},
        })

    def _create_file(self, file_path: str, content: str) -> Dict[str, Any]:
        """创建文件"""
        if not file_path:
            return self._error("未指定文件路径")
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        allowed, reason = check_file_access(file_path)
        if not allowed:
            audit_log.log_block('create', file_path, reason)
            return self._error(f"安全拦截: {reason}")

        if os.path.exists(file_path):
            return self._warning(f"文件已存在: {file_path}")

        success, msg = FileHelper.write_file(file_path, content)
        if not success:
            return self._error(msg)

        audit_log.log_success('create', file_path, f'size={len(content)}')
        return self._success(f"成功创建: {file_path}", {'path': file_path, 'size': len(content)})

    def _modify_file(self, file_path: str, old_content: str, new_content: str) -> Dict[str, Any]:
        """修改文件（字符串替换）"""
        if not file_path:
            return self._error("未指定文件路径")
        if not old_content:
            return self._error("未指定要替换的内容")
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        allowed, reason = check_file_access(file_path)
        if not allowed:
            audit_log.log_block('modify', file_path, reason)
            return self._error(f"安全拦截: {reason}")

        success, content = FileHelper.read_file(file_path)
        if not success:
            return self._error(content)

        if old_content not in content:
            return self._warning("未找到要替换的内容")

        count = content.count(old_content)
        new_file_content = content.replace(old_content, new_content)
        success, msg = FileHelper.write_file(file_path, new_file_content)
        if not success:
            return self._error(msg)

        audit_log.log_success('modify', file_path, f'replacements={count}')
        return self._success(f"成功修改: {file_path}，替换了 {count} 处", {'path': file_path, 'replacements': count})

    def _list_files(self, pattern: str = '*', directory: str = '.') -> Dict[str, Any]:
        """遍历目录列出文件"""
        if not os.path.isabs(directory):
            directory = os.path.abspath(directory)

        allowed, reason = check_file_access(directory)
        if not allowed:
            audit_log.log_block('list', directory, reason)
            return self._error(f"安全拦截: {reason}")

        if not os.path.isdir(directory):
            return self._error(f"目录不存在: {directory}")

        files = FileHelper.find_files(directory, pattern)
        from config.settings import CODE_FILE_EXTENSIONS

        # 按扩展名分组
        by_type = {}
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            by_type.setdefault(ext, []).append({
                'path': f, 'name': os.path.basename(f), 'size': os.path.getsize(f),
            })

        summary_parts = [f"在 {directory} 中找到 {len(files)} 个匹配 '{pattern}' 的文件:"]
        for ext, file_list in sorted(by_type.items()):
            type_name = CODE_FILE_EXTENSIONS.get(ext, ext or '无扩展名')
            summary_parts.append(f"\n  {type_name} ({ext}): {len(file_list)} 个")
            for fi in file_list[:10]:
                summary_parts.append(f"    - {fi['name']} ({fi['size']/1024:.1f} KB)")
            if len(file_list) > 10:
                summary_parts.append(f"    ... 还有 {len(file_list) - 10} 个")

        audit_log.log_success('list', directory, f'count={len(files)}')
        return self._success(f"找到 {len(files)} 个文件", {
            'files': files, 'summary': '\n'.join(summary_parts), 'count': len(files),
        })

    def _search_files(self, keyword: str, directory: str, pattern: str = '*.py') -> Dict[str, Any]:
        """在文件中搜索关键词"""
        if not keyword:
            return self._error("未指定搜索关键词")
        if not os.path.isabs(directory):
            directory = os.path.abspath(directory)

        allowed, reason = check_file_access(directory)
        if not allowed:
            return self._error(f"安全拦截: {reason}")

        results = FileHelper.search_in_files(directory, keyword, pattern)

        summary_parts = [f"搜索 '{keyword}' 在 {pattern} 文件中，找到 {len(results)} 处匹配:"]
        for r in results[:20]:
            rel_path = os.path.relpath(r['file'], directory)
            summary_parts.append(f"  {rel_path}:{r['line_num']}: {r['line_content'][:80]}")
        if len(results) > 20:
            summary_parts.append(f"  ... 还有 {len(results) - 20} 处匹配")

        return self._success(f"找到 {len(results)} 处匹配", {
            'results': results, 'summary': '\n'.join(summary_parts), 'count': len(results),
        })
