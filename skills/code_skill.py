# -*- coding: utf-8 -*-
"""
LLM 代码辅助 Skill
调用大模型进行代码审查、生成测试、补全注释、重构优化
无 API Key 时使用本地规则引擎降级处理
"""

import os
from typing import Any, Dict, List

from base.skill_base import BaseSkill
from base.llm_client import LLMClient
from utils.file_helper import FileHelper
from utils.security import check_file_access
from utils.logger import get_logger

logger = get_logger("devagent.skill.code")

# LLM 系统提示词
SYSTEM_PROMPTS = {
    'review': """你是一个资深代码审查专家。请审查用户提供的代码，从以下维度分析：
1. 潜在 Bug 和错误风险
2. 代码风格和规范问题
3. 性能优化建议
4. 安全隐患
5. 最佳实践建议

请用中文回复，格式清晰，每个问题标注严重程度（错误/警告/建议）。""",

    'test': """你是一个专业的 Python 测试工程师。请为用户提供的代码生成完整的单元测试。
要求：
1. 使用 pytest 框架
2. 覆盖正常流程、边界条件、异常情况
3. 每个测试函数有清晰的文档说明
4. 使用 mock 隔离外部依赖
5. 测试覆盖率尽量高""",

    'comment': """你是一个代码文档专家。请为用户提供的代码补充完整的文档注释。
要求：
1. 每个函数/方法添加 docstring（Google 风格）
2. 模块级别添加文件说明
3. 复杂逻辑添加行内注释
4. 参数类型和返回值类型标注
5. 保留原有代码逻辑不变，只添加注释""",

    'refactor': """你是一个代码重构专家。请分析用户提供的代码并给出重构优化方案。
要求：
1. 识别代码异味（重复代码、过长函数、深层嵌套等）
2. 提供具体的重构建议和示例代码
3. 遵循 SOLID 原则和 Python 最佳实践
4. 保持功能不变的前提下提升代码质量
5. 优先处理影响最大的问题""",
}


class CodeSkill(BaseSkill):
    """
    LLM 代码辅助 Skill

    功能：
    - AI 代码审查（Bug 扫描）
    - 自动生成单元测试
    - 批量补全函数注释
    - 代码重构优化建议

    无 API Key 时降级为本地规则引擎
    """

    def __init__(self, llm_client: LLMClient = None):
        super().__init__()
        self._name = "CodeSkill"
        self._description = "LLM 代码辅助：Bug 扫描、生成测试、补注释、重构优化"
        self._llm = llm_client

    def set_llm(self, llm_client: LLMClient):
        """设置 LLM 客户端"""
        self._llm = llm_client

    def can_handle(self, intent: str, params: Dict[str, Any] = None) -> bool:
        return intent in ['code_review', 'code_test', 'code_comment', 'code_refactor']

    def execute(self, task: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        if params is None:
            params = {}

        action = params.get('action', 'review')
        file_path = params.get('file_path', '')

        if not file_path and not params.get('directory'):
            return self._error("未指定要分析的文件或目录")

        # 单文件分析
        if file_path:
            return self._analyze_file(file_path, action)

        # 目录批量分析
        if params.get('directory'):
            return self._analyze_directory(
                params['directory'], action, params.get('pattern', '*.py')
            )

        return self._error("未指定分析目标")

    def _analyze_file(self, file_path: str, action: str) -> Dict[str, Any]:
        """分析单个文件"""
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        allowed, reason = check_file_access(file_path)
        if not allowed:
            return self._error(f"安全拦截: {reason}")

        success, content = FileHelper.read_file(file_path)
        if not success:
            return self._error(content)

        if self._llm and self._llm.available:
            return self._llm_analyze(file_path, content, action)
        else:
            return self._local_analyze(file_path, content, action)

    def _analyze_directory(self, directory: str, action: str, pattern: str) -> Dict[str, Any]:
        """批量分析目录中的文件"""
        if not os.path.isabs(directory):
            directory = os.path.abspath(directory)

        files = FileHelper.find_files(directory, pattern)
        if not files:
            return self._error(f"未找到匹配 {pattern} 的文件")

        results = []
        for fp in files[:20]:  # 限制最多20个文件
            result = self._analyze_file(fp, action)
            results.append(result)

        ok_count = sum(1 for r in results if r.get('success'))
        return self._success(f"分析完成: {ok_count}/{len(results)} 个文件", {
            'files': results, 'total': len(results), 'success_count': ok_count,
        })

    def _llm_analyze(self, file_path: str, content: str, action: str) -> Dict[str, Any]:
        """使用 LLM 分析代码"""
        system_prompt = SYSTEM_PROMPTS.get(action, SYSTEM_PROMPTS['review'])
        prompt = f"请分析以下代码文件 ({os.path.basename(file_path)}):\n\n```python\n{content}\n```"

        logger.info(f"LLM {action}: {file_path}")
        result = self._llm.chat([{"role": "user", "content": prompt}], system_prompt)

        if result['success']:
            return self._success(f"AI 分析完成: {file_path}", {
                'file': file_path, 'analysis': result['content'], 'mode': 'llm',
            })
        else:
            logger.warning(f"LLM 调用失败，降级为本地模式: {result['error']}")
            return self._local_analyze(file_path, content, action)

    def _local_analyze(self, file_path: str, content: str, action: str) -> Dict[str, Any]:
        """本地规则引擎分析（降级方案）"""
        from config.settings import CODE_REVIEW_RULES, CODE_SMELL_PATTERNS

        lines = content.split('\n')
        issues = []

        # 代码风格检查
        for i, line in enumerate(lines, 1):
            if len(line) > CODE_REVIEW_RULES['max_line_length']:
                issues.append({
                    'type': 'style', 'severity': 'warning', 'line': i,
                    'message': f"行长度超过 {CODE_REVIEW_RULES['max_line_length']} 字符",
                })
            if line != line.rstrip():
                issues.append({
                    'type': 'style', 'severity': 'info', 'line': i,
                    'message': '行尾有多余空格',
                })

        # 潜在 Bug 检查
        import re
        for i, line in enumerate(lines, 1):
            if re.search(CODE_SMELL_PATTERNS['empty_except'], line):
                issues.append({
                    'type': 'bug', 'severity': 'error', 'line': i,
                    'message': '空的 except 块会隐藏异常',
                })
            if re.search(CODE_SMELL_PATTERNS['todo_fixme'], line, re.IGNORECASE):
                issues.append({
                    'type': 'todo', 'severity': 'info', 'line': i,
                    'message': '存在 TODO/FIXME 标记',
                })

        # 复杂度检查
        if len(lines) > CODE_REVIEW_RULES['max_file_lines']:
            issues.append({
                'type': 'complexity', 'severity': 'warning', 'line': 0,
                'message': f"文件行数过多 ({len(lines)} > {CODE_REVIEW_RULES['max_file_lines']})",
            })

        # 评分
        score = 100.0
        for issue in issues:
            if issue['severity'] == 'error': score -= 10
            elif issue['severity'] == 'warning': score -= 3
            else: score -= 0.5
        score = max(0, min(100, score))

        action_names = {
            'review': '代码审查', 'test': '测试生成',
            'comment': '注释补全', 'refactor': '重构分析',
        }

        msg = f"{action_names.get(action, '分析')}完成 (本地模式): {file_path}\n"
        msg += f"评分: {score:.1f}/100 | 问题: {len(issues)} 个\n"
        if not self._llm or not self._llm.available:
            msg += "提示: 配置 LLM_API_KEY 可获得 AI 深度分析"

        return self._success(msg, {
            'file': file_path, 'score': score, 'issues': issues, 'mode': 'local',
        })
