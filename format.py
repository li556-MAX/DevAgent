# -*- coding: utf-8 -*-
"""
代码格式化脚本
一键统一项目代码风格
"""

import os
import sys
import subprocess


def find_python_files(directory: str) -> list:
    """查找所有 Python 文件"""
    py_files = []
    ignore_dirs = {'venv', '.venv', '__pycache__', '.git', 'node_modules', '.idea', '.vscode', 'logs'}

    for root, dirs, files in os.walk(directory):
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        for f in files:
            if f.endswith('.py'):
                py_files.append(os.path.join(root, f))

    return py_files


def format_with_black(files: list) -> bool:
    """使用 black 格式化"""
    try:
        result = subprocess.run(
            ['black', '--line-length', '120', '--quiet'] + files,
            capture_output=True, text=True,
        )
        if result.returncode == 0:
            print(f"[OK] black 格式化完成: {len(files)} 个文件")
            return True
        else:
            print(f"[WARN] black 格式化部分失败: {result.stderr[:200]}")
            return False
    except FileNotFoundError:
        print("[SKIP] black 未安装，跳过 (pip install black)")
        return False


def format_with_autopep8(files: list) -> bool:
    """使用 autopep8 格式化（black 的替代方案）"""
    try:
        result = subprocess.run(
            ['autopep8', '--in-place', '--aggressive', '--max-line-length', '120'] + files,
            capture_output=True, text=True,
        )
        if result.returncode == 0:
            print(f"[OK] autopep8 格式化完成: {len(files)} 个文件")
            return True
        else:
            print(f"[WARN] autopep8 格式化部分失败")
            return False
    except FileNotFoundError:
        print("[SKIP] autopep8 未安装，跳过 (pip install autopep8)")
        return False


def main():
    """主函数"""
    project_root = os.path.dirname(os.path.abspath(__file__))
    print(f"项目目录: {project_root}")
    print("=" * 50)

    # 查找 Python 文件
    py_files = find_python_files(project_root)
    print(f"找到 {len(py_files)} 个 Python 文件")

    if not py_files:
        print("没有需要格式化的文件")
        return

    # 优先使用 black，回退到 autopep8
    if not format_with_black(py_files):
        format_with_autopep8(py_files)

    print("\n格式化完成！")


if __name__ == '__main__':
    main()
