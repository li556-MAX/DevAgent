# -*- coding: utf-8 -*-
"""
文件操作 Skill
提供文件读取、创建、修改、目录遍历等功能
"""

import os
import glob
from typing import Any, Dict, List, Optional

from .base_skill import BaseSkill
from config import DEFAULT_ENCODING, MAX_FILE_LINES, CODE_FILE_EXTENSIONS


class FileSkill(BaseSkill):
    """
    文件操作 Skill

    功能：
    - 读取文件内容
    - 创建新文件
    - 修改文件内容
    - 遍历项目目录
    """

    def __init__(self):
        super().__init__()
        self._name = "FileSkill"
        self._description = "文件操作技能：读取、创建、修改文件，遍历目录"

    def can_handle(self, intent: str, params: Dict[str, Any] = None) -> bool:
        """
        判断是否为文件操作意图

        Args:
            intent: 用户意图
            params: 参数

        Returns:
            bool: 是否为文件操作相关意图
        """
        file_intents = ['file_read', 'file_create', 'file_modify', 'file_list']
        return intent in file_intents

    def execute(self, task: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        执行文件操作任务

        Args:
            task: 原始任务描述
            params: 任务参数，包含：
                - action: 操作类型 (read/create/modify/list)
                - file_path: 文件路径
                - content: 文件内容（创建/修改时）
                - pattern: 文件匹配模式（遍历时）

        Returns:
            Dict: 执行结果
        """
        if params is None:
            params = {}

        action = params.get('action', '')

        # 根据操作类型分发执行
        if action == 'read':
            return self._read_file(params.get('file_path', ''))
        elif action == 'create':
            return self._create_file(
                params.get('file_path', ''),
                params.get('content', '')
            )
        elif action == 'modify':
            return self._modify_file(
                params.get('file_path', ''),
                params.get('old_content', ''),
                params.get('new_content', '')
            )
        elif action == 'list':
            return self._list_files(
                params.get('pattern', '*'),
                params.get('directory', '.')
            )
        else:
            return self._error(f"不支持的文件操作类型: {action}")

    def _read_file(self, file_path: str) -> Dict[str, Any]:
        """
        读取文件内容

        Args:
            file_path: 文件路径

        Returns:
            Dict: 包含文件内容的结果
        """
        # 验证文件路径
        if not file_path:
            return self._error("未指定文件路径")

        # 处理相对路径
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        # 检查文件是否存在
        if not os.path.exists(file_path):
            return self._error(f"文件不存在: {file_path}")

        # 检查是否为文件
        if not os.path.isfile(file_path):
            return self._error(f"路径不是文件: {file_path}")

        try:
            # 读取文件内容
            with open(file_path, 'r', encoding=DEFAULT_ENCODING) as f:
                lines = f.readlines()

            # 检查文件行数
            if len(lines) > MAX_FILE_LINES:
                return self._warning(
                    f"文件行数超过限制 ({len(lines)} > {MAX_FILE_LINES})，仅显示前 {MAX_FILE_LINES} 行"
                )

            # 构建带行号的内容
            numbered_content = []
            for i, line in enumerate(lines, 1):
                numbered_content.append(f"{i:4d} | {line.rstrip()}")

            content = '\n'.join(numbered_content)

            # 获取文件信息
            file_info = {
                'path': file_path,
                'name': os.path.basename(file_path),
                'size': os.path.getsize(file_path),
                'lines': len(lines),
                'extension': os.path.splitext(file_path)[1],
            }

            return self._success(
                f"成功读取文件: {file_path}",
                {'content': content, 'info': file_info}
            )

        except UnicodeDecodeError:
            return self._error(f"文件编码错误，无法以 {DEFAULT_ENCODING} 读取")
        except PermissionError:
            return self._error(f"没有权限读取文件: {file_path}")
        except Exception as e:
            return self._error(f"读取文件失败: {str(e)}")

    def _create_file(self, file_path: str, content: str) -> Dict[str, Any]:
        """
        创建新文件

        Args:
            file_path: 文件路径
            content: 文件内容

        Returns:
            Dict: 创建结果
        """
        # 验证参数
        if not file_path:
            return self._error("未指定文件路径")

        # 处理相对路径
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        # 检查文件是否已存在
        if os.path.exists(file_path):
            return self._warning(f"文件已存在: {file_path}")

        try:
            # 确保目录存在
            dir_path = os.path.dirname(file_path)
            if dir_path and not os.path.exists(dir_path):
                os.makedirs(dir_path, exist_ok=True)

            # 创建文件
            with open(file_path, 'w', encoding=DEFAULT_ENCODING) as f:
                f.write(content)

            return self._success(
                f"成功创建文件: {file_path}",
                {'path': file_path, 'size': len(content)}
            )

        except PermissionError:
            return self._error(f"没有权限创建文件: {file_path}")
        except Exception as e:
            return self._error(f"创建文件失败: {str(e)}")

    def _modify_file(self, file_path: str, old_content: str, new_content: str) -> Dict[str, Any]:
        """
        修改文件内容（替换指定内容）

        Args:
            file_path: 文件路径
            old_content: 原内容
            new_content: 新内容

        Returns:
            Dict: 修改结果
        """
        # 验证参数
        if not file_path:
            return self._error("未指定文件路径")

        if not old_content:
            return self._error("未指定要替换的内容")

        # 处理相对路径
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        # 检查文件是否存在
        if not os.path.exists(file_path):
            return self._error(f"文件不存在: {file_path}")

        try:
            # 读取原文件内容
            with open(file_path, 'r', encoding=DEFAULT_ENCODING) as f:
                content = f.read()

            # 检查原内容是否存在
            if old_content not in content:
                return self._warning("未找到要替换的内容")

            # 执行替换
            new_file_content = content.replace(old_content, new_content)
            replace_count = content.count(old_content)

            # 写入新内容
            with open(file_path, 'w', encoding=DEFAULT_ENCODING) as f:
                f.write(new_file_content)

            return self._success(
                f"成功修改文件: {file_path}，替换了 {replace_count} 处",
                {'path': file_path, 'replacements': replace_count}
            )

        except PermissionError:
            return self._error(f"没有权限修改文件: {file_path}")
        except Exception as e:
            return self._error(f"修改文件失败: {str(e)}")

    def _list_files(self, pattern: str = '*', directory: str = '.') -> Dict[str, Any]:
        """
        遍历目录，列出匹配的文件

        Args:
            pattern: 文件匹配模式（如 *.py, *.js）
            directory: 目标目录

        Returns:
            Dict: 文件列表结果
        """
        # 处理相对路径
        if not os.path.isabs(directory):
            directory = os.path.abspath(directory)

        # 检查目录是否存在
        if not os.path.exists(directory):
            return self._error(f"目录不存在: {directory}")

        if not os.path.isdir(directory):
            return self._error(f"路径不是目录: {directory}")

        try:
            # 构建 glob 模式
            glob_pattern = os.path.join(directory, '**', pattern)

            # 使用递归匹配查找文件
            files = glob.glob(glob_pattern, recursive=True)

            # 只保留文件（排除目录）
            files = [f for f in files if os.path.isfile(f)]

            # 按文件类型分组
            files_by_type = {}
            for file_path in files:
                ext = os.path.splitext(file_path)[1].lower()
                if ext not in files_by_type:
                    files_by_type[ext] = []
                files_by_type[ext].append({
                    'path': file_path,
                    'name': os.path.basename(file_path),
                    'size': os.path.getsize(file_path),
                })

            # 构建结果摘要
            summary_lines = [f"在 {directory} 中找到 {len(files)} 个匹配 '{pattern}' 的文件:"]

            for ext, file_list in sorted(files_by_type.items()):
                type_name = CODE_FILE_EXTENSIONS.get(ext, ext or '无扩展名')
                summary_lines.append(f"\n📁 {type_name} ({ext}): {len(file_list)} 个")
                for file_info in file_list[:10]:  # 每种类型最多显示10个
                    size_kb = file_info['size'] / 1024
                    summary_lines.append(f"   - {file_info['name']} ({size_kb:.1f} KB)")
                if len(file_list) > 10:
                    summary_lines.append(f"   ... 还有 {len(file_list) - 10} 个文件")

            summary = '\n'.join(summary_lines)

            return self._success(
                f"找到 {len(files)} 个匹配文件",
                {'files': files, 'summary': summary, 'count': len(files)}
            )

        except Exception as e:
            return self._error(f"遍历目录失败: {str(e)}")

    def _warning(self, message: str) -> Dict[str, Any]:
        """
        构造警告响应

        Args:
            message: 警告消息

        Returns:
            Dict: 警告响应
        """
        return {
            'success': True,
            'message': message,
            'type': 'warning',
        }
