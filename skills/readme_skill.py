# -*- coding: utf-8 -*-
"""
README 自动生成 Skill
读取整个项目结构，自动调用 LLM 生成完整 README.md
"""

import os
from typing import Any, Dict, List

from base.skill_base import BaseSkill
from base.llm_client import LLMClient
from utils.file_helper import FileHelper
from utils.logger import get_logger

logger = get_logger("devagent.skill.readme")

README_SYSTEM_PROMPT = """你是一个技术文档专家。请根据用户提供的项目结构和代码信息，生成一份专业的 README.md 文档。

要求：
1. 使用中文编写
2. 包含以下板块：项目简介、技术栈、环境安装教程、功能清单、使用示例、项目结构说明、拓展方向
3. 使用 Markdown 格式，包含代码块示例
4. 简洁专业，适合放在 GitHub 上展示
5. 包含 badge 徽章（Python 版本、License 等）"""


class ReadmeSkill(BaseSkill):
    """
    README 自动生成 Skill

    功能：
    - 扫描项目目录结构
    - 读取关键文件提取信息
    - 调用 LLM 生成完整 README.md
    - 无 LLM 时使用模板生成
    """

    def __init__(self, llm_client: LLMClient = None):
        super().__init__()
        self._name = "ReadmeSkill"
        self._description = "文档生成：自动生成项目 README.md"
        self._llm = llm_client

    def set_llm(self, llm_client: LLMClient):
        """设置 LLM 客户端"""
        self._llm = llm_client

    def can_handle(self, intent: str, params: Dict[str, Any] = None) -> bool:
        return intent == 'generate_readme'

    def execute(self, task: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        if params is None:
            params = {}

        directory = params.get('directory', os.getcwd())
        if not os.path.isabs(directory):
            directory = os.path.abspath(directory)

        if not os.path.isdir(directory):
            return self._error(f"目录不存在: {directory}")

        # 扫描项目结构
        project_info = self._scan_project(directory)

        # 生成 README
        if self._llm and self._llm.available:
            return self._generate_with_llm(directory, project_info)
        else:
            return self._generate_with_template(directory, project_info)

    def _scan_project(self, directory: str) -> Dict[str, Any]:
        """扫描项目结构和关键信息"""
        info = {
            'name': os.path.basename(directory),
            'files': [],
            'py_files': [],
            'has_git': os.path.isdir(os.path.join(directory, '.git')),
            'has_requirements': os.path.isfile(os.path.join(directory, 'requirements.txt')),
            'has_tests': os.path.isdir(os.path.join(directory, 'tests')),
            'structure': '',
        }

        # 扫描文件结构
        ignore_dirs = {'venv', '.venv', '__pycache__', '.git', 'node_modules', '.idea', '.vscode', 'logs'}
        structure_lines = []

        for root, dirs, files in os.walk(directory):
            # 过滤忽略目录
            dirs[:] = [d for d in dirs if d not in ignore_dirs]

            level = root.replace(directory, '').count(os.sep)
            indent = '  ' * level
            dir_name = os.path.basename(root)
            if level > 0:
                structure_lines.append(f"{indent}{dir_name}/")

            sub_indent = '  ' * (level + 1)
            for f in sorted(files):
                if f.endswith(('.pyc', '.pyo', '.class')):
                    continue
                structure_lines.append(f"{sub_indent}{f}")
                info['files'].append(os.path.join(root, f))
                if f.endswith('.py'):
                    info['py_files'].append(os.path.join(root, f))

        info['structure'] = '\n'.join(structure_lines[:100])  # 限制长度

        # 读取 requirements.txt
        req_path = os.path.join(directory, 'requirements.txt')
        if os.path.isfile(req_path):
            ok, content = FileHelper.read_file(req_path)
            if ok:
                info['requirements'] = content

        # 读取现有 README（如果有）
        readme_path = os.path.join(directory, 'README.md')
        if os.path.isfile(readme_path):
            ok, content = FileHelper.read_file(readme_path, max_lines=20)
            if ok:
                info['existing_readme_preview'] = content

        return info

    def _generate_with_llm(self, directory: str, info: Dict) -> Dict[str, Any]:
        """使用 LLM 生成 README"""
        prompt = f"""请为以下项目生成 README.md：

项目名称: {info['name']}
Python 文件数: {len(info['py_files'])}
总文件数: {len(info['files'])}
有 Git: {info['has_git']}
有 tests 目录: {info['has_tests']}

项目结构:
{info['structure']}

{f"requirements.txt 内容:{chr(10)}{info.get('requirements', '无')}" if info.get('requirements') else ""}

请生成完整的 README.md 内容。"""

        logger.info(f"LLM 生成 README: {directory}")
        result = self._llm.chat([{"role": "user", "content": prompt}], README_SYSTEM_PROMPT)

        if result['success']:
            readme_content = result['content']
            # 写入文件
            readme_path = os.path.join(directory, 'README.md')
            FileHelper.write_file(readme_path, readme_content)
            return self._success(f"README.md 已生成: {readme_path}", {
                'path': readme_path, 'content': readme_content, 'mode': 'llm',
            })
        else:
            logger.warning(f"LLM 生成失败，降级为模板: {result['error']}")
            return self._generate_with_template(directory, info)

    def _generate_with_template(self, directory: str, info: Dict) -> Dict[str, Any]:
        """使用模板生成 README（降级方案）"""
        name = info['name']
        py_count = len(info['py_files'])
        total_count = len(info['files'])

        content = f"""# {name}

一个基于 Python 的本地开发智能助手。

## 项目结构

```
{info['structure'][:2000]}
```

## 环境要求

- Python 3.8+
{"- Git" if info['has_git'] else ""}

## 安装

```bash
cd {name}
python -m venv venv
# Windows
venv\\Scripts\\activate
# Linux/Mac
source venv/bin/activate
{"pip install -r requirements.txt" if info['has_requirements'] else "pip install -r requirements.txt"}
```

## 使用

```bash
python main.py
```

## 项目统计

- Python 文件: {py_count} 个
- 总文件数: {total_count} 个
{"- 包含测试目录" if info['has_tests'] else "- 暂无测试"}

## License

MIT License
"""

        readme_path = os.path.join(directory, 'README.md')
        FileHelper.write_file(readme_path, content)

        msg = f"README.md 已生成 (模板模式): {readme_path}"
        if not self._llm or not self._llm.available:
            msg += "\n提示: 配置 LLM_API_KEY 可生成更丰富的文档"

        return self._success(msg, {'path': readme_path, 'content': content, 'mode': 'template'})
