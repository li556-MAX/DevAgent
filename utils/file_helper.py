# -*- coding: utf-8 -*-
"""
通用文件读写工具
提供安全的文件操作方法，统一异常处理
"""

import os
import glob
from typing import List, Optional, Tuple


class FileHelper:
    """通用文件操作工具类"""

    @staticmethod
    def read_file(file_path: str, encoding: str = 'utf-8', max_lines: int = None) -> Tuple[bool, str]:
        """
        安全读取文件内容

        Args:
            file_path: 文件路径
            encoding: 文件编码
            max_lines: 最大读取行数

        Returns:
            Tuple[bool, str]: (是否成功, 文件内容或错误信息)
        """
        try:
            if not os.path.exists(file_path):
                return False, f"文件不存在: {file_path}"

            if not os.path.isfile(file_path):
                return False, f"路径不是文件: {file_path}"

            with open(file_path, 'r', encoding=encoding) as f:
                if max_lines:
                    lines = []
                    for i, line in enumerate(f):
                        if i >= max_lines:
                            break
                        lines.append(line)
                    content = ''.join(lines)
                else:
                    content = f.read()

            return True, content

        except UnicodeDecodeError:
            return False, f"文件编码错误，无法以 {encoding} 读取"
        except PermissionError:
            return False, f"没有权限读取文件: {file_path}"
        except Exception as e:
            return False, f"读取文件失败: {str(e)}"

    @staticmethod
    def write_file(file_path: str, content: str, encoding: str = 'utf-8') -> Tuple[bool, str]:
        """
        安全写入文件

        Args:
            file_path: 文件路径
            content: 写入内容
            encoding: 文件编码

        Returns:
            Tuple[bool, str]: (是否成功, 消息)
        """
        try:
            # 确保目录存在
            dir_path = os.path.dirname(file_path)
            if dir_path:
                os.makedirs(dir_path, exist_ok=True)

            with open(file_path, 'w', encoding=encoding) as f:
                f.write(content)

            return True, f"成功写入文件: {file_path}"

        except PermissionError:
            return False, f"没有权限写入文件: {file_path}"
        except Exception as e:
            return False, f"写入文件失败: {str(e)}"

    @staticmethod
    def find_files(directory: str, pattern: str = '*', recursive: bool = True) -> List[str]:
        """
        查找匹配的文件

        Args:
            directory: 搜索目录
            pattern: glob 模式
            recursive: 是否递归搜索

        Returns:
            List[str]: 匹配的文件路径列表
        """
        if not os.path.isdir(directory):
            return []

        if recursive:
            glob_pattern = os.path.join(directory, '**', pattern)
            files = glob.glob(glob_pattern, recursive=True)
        else:
            glob_pattern = os.path.join(directory, pattern)
            files = glob.glob(glob_pattern)

        return [f for f in files if os.path.isfile(f)]

    @staticmethod
    def search_in_files(directory: str, keyword: str, pattern: str = '*.py') -> List[dict]:
        """
        在文件中搜索关键词

        Args:
            directory: 搜索目录
            keyword: 搜索关键词
            pattern: 文件匹配模式

        Returns:
            List[dict]: 匹配结果列表，每项包含 file, line_num, line_content
        """
        results = []
        files = FileHelper.find_files(directory, pattern)

        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    for line_num, line in enumerate(f, 1):
                        if keyword.lower() in line.lower():
                            results.append({
                                'file': file_path,
                                'line_num': line_num,
                                'line_content': line.rstrip(),
                            })
            except Exception:
                continue

        return results

    @staticmethod
    def ensure_dir(dir_path: str) -> bool:
        """确保目录存在"""
        try:
            os.makedirs(dir_path, exist_ok=True)
            return True
        except Exception:
            return False
