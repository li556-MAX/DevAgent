# -*- coding: utf-8 -*-
"""
代码审查 Skill
提供代码质量检查、潜在 BUG 识别、优化建议等功能
"""

import os
import re
from typing import Any, Dict, List, Optional, Tuple

from .base_skill import BaseSkill
from config import (
    CODE_FILE_EXTENSIONS,
    CODE_REVIEW_RULES,
    CODE_SMELL_PATTERNS,
    REVIEW_WEIGHTS,
    DEFAULT_ENCODING,
)


class CodeReviewSkill(BaseSkill):
    """
    代码审查 Skill

    功能：
    - 读取代码文件
    - 代码风格检查
    - 潜在 BUG 识别
    - 优化建议生成
    - 代码质量评分
    """

    def __init__(self):
        super().__init__()
        self._name = "CodeReviewSkill"
        self._description = "代码审查技能：检查代码质量、查找潜在问题、提供优化建议"

    def can_handle(self, intent: str, params: Dict[str, Any] = None) -> bool:
        """
        判断是否为代码审查意图

        Args:
            intent: 用户意图
            params: 参数

        Returns:
            bool: 是否为代码审查相关意图
        """
        return intent == 'code_review'

    def execute(self, task: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        执行代码审查任务

        Args:
            task: 原始任务描述
            params: 任务参数，包含：
                - file_path: 文件路径（单个文件审查）
                - files: 文件列表（批量审查）
                - directory: 目录路径（审查整个目录）

        Returns:
            Dict: 审查结果
        """
        if params is None:
            params = {}

        # 确定要审查的文件
        files_to_review = []

        if 'file_path' in params:
            # 单个文件
            files_to_review = [params['file_path']]
        elif 'files' in params:
            # 文件列表
            files_to_review = params['files']
        elif 'directory' in params:
            # 遍历目录
            directory = params['directory']
            pattern = params.get('pattern', '*.py')
            files_to_review = self._find_code_files(directory, pattern)
        else:
            return self._error("未指定要审查的文件或目录")

        if not files_to_review:
            return self._error("未找到要审查的文件")

        # 执行审查
        return self._review_files(files_to_review)

    def _find_code_files(self, directory: str, pattern: str = '*.py') -> List[str]:
        """
        查找目录中的代码文件

        Args:
            directory: 目录路径
            pattern: 文件匹配模式

        Returns:
            List: 文件路径列表
        """
        import glob

        if not os.path.isabs(directory):
            directory = os.path.abspath(directory)

        # 构建 glob 模式
        glob_pattern = os.path.join(directory, '**', pattern)
        files = glob.glob(glob_pattern, recursive=True)

        # 过滤，只保留文件
        return [f for f in files if os.path.isfile(f)]

    def _review_files(self, files: List[str]) -> Dict[str, Any]:
        """
        批量审查文件

        Args:
            files: 文件路径列表

        Returns:
            Dict: 审查结果
        """
        results = []
        total_score = 0

        for file_path in files:
            result = self._review_single_file(file_path)
            results.append(result)
            if result.get('score'):
                total_score += result['score']

        # 计算平均分
        avg_score = total_score / len(results) if results else 0

        # 构建摘要
        issues_count = sum(len(r.get('issues', [])) for r in results)
        warnings_count = sum(len(r.get('warnings', [])) for r in results)

        summary = f"审查完成: {len(results)} 个文件, "
        summary += f"{issues_count} 个问题, {warnings_count} 个警告, "
        summary += f"平均评分: {avg_score:.1f}/100"

        return self._success(
            summary,
            {
                'files': results,
                'total_files': len(results),
                'total_issues': issues_count,
                'total_warnings': warnings_count,
                'average_score': avg_score,
            }
        )

    def _review_single_file(self, file_path: str) -> Dict[str, Any]:
        """
        审查单个文件

        Args:
            file_path: 文件路径

        Returns:
            Dict: 审查结果
        """
        # 处理相对路径
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        # 检查文件是否存在
        if not os.path.exists(file_path):
            return {
                'file': file_path,
                'success': False,
                'error': f"文件不存在: {file_path}",
            }

        try:
            # 读取文件内容
            with open(file_path, 'r', encoding=DEFAULT_ENCODING) as f:
                content = f.read()
                lines = content.split('\n')

            # 获取文件信息
            file_ext = os.path.splitext(file_path)[1]
            file_type = CODE_FILE_EXTENSIONS.get(file_ext, 'Unknown')

            # 执行各项检查
            style_issues = self._check_style(lines, file_path)
            complexity_issues = self._check_complexity(lines, file_path)
            bug_potentials = self._check_potential_bugs(content, lines, file_path)
            best_practices = self._check_best_practices(content, lines, file_path)

            # 收集所有问题
            all_issues = style_issues + complexity_issues + bug_potentials + best_practices

            # 计算评分
            score = self._calculate_score(
                style_issues, complexity_issues, bug_potentials, best_practices
            )

            # 生成优化建议
            suggestions = self._generate_suggestions(
                style_issues, complexity_issues, bug_potentials, best_practices
            )

            return {
                'file': file_path,
                'file_type': file_type,
                'lines': len(lines),
                'success': True,
                'score': score,
                'issues': all_issues,
                'suggestions': suggestions,
                'details': {
                    'style': len(style_issues),
                    'complexity': len(complexity_issues),
                    'potential_bugs': len(bug_potentials),
                    'best_practices': len(best_practices),
                },
            }

        except UnicodeDecodeError:
            return {
                'file': file_path,
                'success': False,
                'error': "文件编码错误，无法读取",
            }
        except Exception as e:
            return {
                'file': file_path,
                'success': False,
                'error': f"审查失败: {str(e)}",
            }

    def _check_style(self, lines: List[str], file_path: str) -> List[Dict]:
        """
        检查代码风格

        Args:
            lines: 代码行列表
            file_path: 文件路径

        Returns:
            List: 风格问题列表
        """
        issues = []
        max_line_length = CODE_REVIEW_RULES['max_line_length']

        for i, line in enumerate(lines, 1):
            # 检查行长度
            if len(line) > max_line_length:
                issues.append({
                    'type': 'style',
                    'severity': 'warning',
                    'line': i,
                    'message': f"行长度超过 {max_line_length} 字符 ({len(line)} 字符)",
                    'rule': 'max_line_length',
                })

            # 检查尾随空格
            if line != line.rstrip():
                issues.append({
                    'type': 'style',
                    'severity': 'info',
                    'line': i,
                    'message': "行尾有多余空格",
                    'rule': 'trailing_whitespace',
                })

            # 检查 Tab 和空格混用
            if '\t' in line and ' ' in line[:len(line) - len(line.lstrip())]:
                issues.append({
                    'type': 'style',
                    'severity': 'warning',
                    'line': i,
                    'message': "Tab 和空格混用进行缩进",
                    'rule': 'mixed_indentation',
                })

        return issues

    def _check_complexity(self, lines: List[str], file_path: str) -> List[Dict]:
        """
        检查代码复杂度

        Args:
            lines: 代码行列表
            file_path: 文件路径

        Returns:
            List: 复杂度问题列表
        """
        issues = []
        max_file_lines = CODE_REVIEW_RULES['max_file_lines']

        # 检查文件总行数
        if len(lines) > max_file_lines:
            issues.append({
                'type': 'complexity',
                'severity': 'warning',
                'line': 0,
                'message': f"文件行数过多 ({len(lines)} > {max_file_lines})，建议拆分",
                'rule': 'max_file_lines',
            })

        # 检查函数/方法长度（简单启发式）
        in_function = False
        function_start = 0
        function_name = ''
        indent_level = 0

        for i, line in enumerate(lines, 1):
            stripped = line.strip()

            # 检测函数定义
            if stripped.startswith('def ') or stripped.startswith('async def '):
                in_function = True
                function_start = i
                # 提取函数名
                match = re.match(r'(?:async\s+)?def\s+(\w+)', stripped)
                function_name = match.group(1) if match else 'unknown'
                indent_level = len(line) - len(line.lstrip())

            # 检测函数结束（通过缩进级别）
            elif in_function and stripped and not stripped.startswith('#'):
                current_indent = len(line) - len(line.lstrip())
                if current_indent <= indent_level and stripped:
                    function_length = i - function_start
                    if function_length > CODE_REVIEW_RULES['max_function_lines']:
                        issues.append({
                            'type': 'complexity',
                            'severity': 'warning',
                            'line': function_start,
                            'message': f"函数 '{function_name}' 过长 ({function_length} 行)，建议拆分",
                            'rule': 'max_function_lines',
                        })
                    in_function = False

        # 检查嵌套深度
        max_nested = 0
        for i, line in enumerate(lines, 1):
            if line.strip():
                indent = len(line) - len(line.lstrip())
                # 假设 4 空格缩进
                nested_level = indent // 4
                max_nested = max(max_nested, nested_level)

        if max_nested > CODE_REVIEW_RULES['nested_depth']:
            issues.append({
                'type': 'complexity',
                'severity': 'warning',
                'line': 0,
                'message': f"嵌套深度过深 ({max_nested} > {CODE_REVIEW_RULES['nested_depth']})，建议重构",
                'rule': 'nested_depth',
            })

        return issues

    def _check_potential_bugs(self, content: str, lines: List[str], file_path: str) -> List[Dict]:
        """
        检查潜在 BUG

        Args:
            content: 文件完整内容
            lines: 代码行列表
            file_path: 文件路径

        Returns:
            List: 潜在问题列表
        """
        issues = []

        # 检查 TODO/FIXME/HACK 标记
        for i, line in enumerate(lines, 1):
            if re.search(CODE_SMELL_PATTERNS['todo_fixme'], line, re.IGNORECASE):
                match = re.search(CODE_SMELL_PATTERNS['todo_fixme'], line, re.IGNORECASE)
                marker = match.group(1) if match else 'TODO'
                issues.append({
                    'type': 'potential_bug',
                    'severity': 'info',
                    'line': i,
                    'message': f"发现 {marker} 标记，需要跟进处理",
                    'rule': 'todo_fixme',
                })

        # 检查空 except 块
        for i, line in enumerate(lines, 1):
            if re.search(CODE_SMELL_PATTERNS['empty_except'], line):
                issues.append({
                    'type': 'potential_bug',
                    'severity': 'error',
                    'line': i,
                    'message': "空的 except 块会隐藏异常，应该指定异常类型",
                    'rule': 'empty_except',
                })

        # 检查裸 raise
        for i, line in enumerate(lines, 1):
            if re.search(CODE_SMELL_PATTERNS['bare_raise'], line):
                issues.append({
                    'type': 'potential_bug',
                    'severity': 'warning',
                    'line': i,
                    'message': "裸 raise 语句，确保在 except 块中使用",
                    'rule': 'bare_raise',
                })

        # 检查全局变量声明
        for i, line in enumerate(lines, 1):
            if re.search(CODE_SMELL_PATTERNS['global_var'], line):
                issues.append({
                    'type': 'potential_bug',
                    'severity': 'warning',
                    'line': i,
                    'message': "使用了 global 关键字，可能导致状态管理问题",
                    'rule': 'global_var',
                })

        # 检查未使用的导入（简单启发式）
        import_lines = []
        for i, line in enumerate(lines, 1):
            if line.strip().startswith('import ') or line.strip().startswith('from '):
                import_lines.append((i, line.strip()))

        # 这里只是简单检查，实际应该用 AST 分析
        for line_num, import_stmt in import_lines:
            # 提取导入的名称
            match = re.search(r'import\s+(\w+)', import_stmt)
            if match:
                import_name = match.group(1)
                # 检查是否在后续代码中使用
                if import_name not in content[content.find(import_stmt) + len(import_stmt):]:
                    issues.append({
                        'type': 'potential_bug',
                        'severity': 'info',
                        'line': line_num,
                        'message': f"可能未使用的导入: {import_name}",
                        'rule': 'unused_import',
                    })

        return issues

    def _check_best_practices(self, content: str, lines: List[str], file_path: str) -> List[Dict]:
        """
        检查最佳实践

        Args:
            content: 文件完整内容
            lines: 代码行列表
            file_path: 文件路径

        Returns:
            List: 最佳实践问题列表
        """
        issues = []

        # 检查是否有模块文档字符串
        if not content.strip().startswith('"""') and not content.strip().startswith("'''"):
            issues.append({
                'type': 'best_practice',
                'severity': 'info',
                'line': 1,
                'message': "缺少模块文档字符串",
                'rule': 'module_docstring',
            })

        # 检查函数是否有文档字符串
        in_function = False
        function_start = 0
        function_name = ''
        has_docstring = False

        for i, line in enumerate(lines, 1):
            stripped = line.strip()

            if stripped.startswith('def ') or stripped.startswith('async def '):
                # 检查前一个函数是否有文档字符串
                if in_function and not has_docstring:
                    issues.append({
                        'type': 'best_practice',
                        'severity': 'info',
                        'line': function_start,
                        'message': f"函数 '{function_name}' 缺少文档字符串",
                        'rule': 'function_docstring',
                    })

                in_function = True
                function_start = i
                match = re.match(r'(?:async\s+)?def\s+(\w+)', stripped)
                function_name = match.group(1) if match else 'unknown'
                has_docstring = False

            # 检测文档字符串
            elif in_function and ('"""' in stripped or "'''" in stripped):
                has_docstring = True

        # 检查最后一个函数
        if in_function and not has_docstring:
            issues.append({
                'type': 'best_practice',
                'severity': 'info',
                'line': function_start,
                'message': f"函数 '{function_name}' 缺少文档字符串",
                'rule': 'function_docstring',
            })

        # 检查魔法数字
        for i, line in enumerate(lines, 1):
            # 排除注释行和常见数字
            if not line.strip().startswith('#'):
                matches = re.findall(CODE_SMELL_PATTERNS['magic_number'], line)
                for match in matches:
                    # 排除常见的数字（0, 1, 2, 10, 100 等）
                    if int(match) not in [0, 1, 2, 10, 100, 1000]:
                        issues.append({
                            'type': 'best_practice',
                            'severity': 'info',
                            'line': i,
                            'message': f"魔法数字: {match}，建议定义为常量",
                            'rule': 'magic_number',
                        })

        return issues

    def _calculate_score(
        self,
        style_issues: List[Dict],
        complexity_issues: List[Dict],
        bug_potentials: List[Dict],
        best_practices: List[Dict]
    ) -> float:
        """
        计算代码质量评分

        Args:
            style_issues: 风格问题
            complexity_issues: 复杂度问题
            bug_potentials: 潜在 BUG
            best_practices: 最佳实践问题

        Returns:
            float: 评分 (0-100)
        """
        # 基础分
        base_score = 100.0

        # 根据问题严重程度扣分
        for issue in style_issues:
            if issue['severity'] == 'error':
                base_score -= 5
            elif issue['severity'] == 'warning':
                base_score -= 2
            else:
                base_score -= 0.5

        for issue in complexity_issues:
            if issue['severity'] == 'error':
                base_score -= 10
            elif issue['severity'] == 'warning':
                base_score -= 5
            else:
                base_score -= 1

        for issue in bug_potentials:
            if issue['severity'] == 'error':
                base_score -= 15
            elif issue['severity'] == 'warning':
                base_score -= 8
            else:
                base_score -= 2

        for issue in best_practices:
            if issue['severity'] == 'error':
                base_score -= 5
            elif issue['severity'] == 'warning':
                base_score -= 2
            else:
                base_score -= 1

        # 确保分数在 0-100 范围内
        return max(0.0, min(100.0, base_score))

    def _generate_suggestions(
        self,
        style_issues: List[Dict],
        complexity_issues: List[Dict],
        bug_potentials: List[Dict],
        best_practices: List[Dict]
    ) -> List[str]:
        """
        生成优化建议

        Args:
            style_issues: 风格问题
            complexity_issues: 复杂度问题
            bug_potentials: 潜在 BUG
            best_practices: 最佳实践问题

        Returns:
            List: 建议列表
        """
        suggestions = []

        # 根据问题类型生成建议
        if style_issues:
            suggestions.append("📐 代码风格: 使用代码格式化工具 (如 black, autopep8) 统一格式")

        if complexity_issues:
            suggestions.append("🔧 复杂度: 考虑将复杂函数拆分为更小的函数，降低嵌套深度")

        if bug_potentials:
            suggestions.append("🐛 潜在问题: 修复空 except 块、处理 TODO/FIXME 标记、移除未使用的导入")

        if best_practices:
            suggestions.append("✨ 最佳实践: 添加文档字符串、避免魔法数字、使用常量定义")

        # 通用建议
        if not suggestions:
            suggestions.append("🎉 代码质量良好，继续保持！")

        return suggestions

    def format_review_report(self, result: Dict[str, Any]) -> str:
        """
        格式化审查报告

        Args:
            result: 审查结果

        Returns:
            str: 格式化的报告
        """
        if not result.get('success'):
            return f"❌ 审查失败: {result.get('error', '未知错误')}"

        data = result.get('data', {})
        files = data.get('files', [])

        report_lines = [
            "=" * 60,
            "📊 代码审查报告",
            "=" * 60,
            "",
            f"📁 审查文件数: {data.get('total_files', 0)}",
            f"⚠️ 问题总数: {data.get('total_issues', 0)}",
            f"🔔 警告总数: {data.get('total_warnings', 0)}",
            f"📈 平均评分: {data.get('average_score', 0):.1f}/100",
            "",
            "-" * 60,
        ]

        # 详细报告
        for file_result in files:
            if not file_result.get('success'):
                report_lines.append(f"\n❌ {file_result['file']}: {file_result.get('error', '')}")
                continue

            report_lines.append(f"\n📄 {file_result['file']}")
            report_lines.append(f"   类型: {file_result.get('file_type', 'Unknown')}")
            report_lines.append(f"   行数: {file_result.get('lines', 0)}")
            report_lines.append(f"   评分: {file_result.get('score', 0):.1f}/100")

            # 列出问题
            issues = file_result.get('issues', [])
            if issues:
                report_lines.append(f"\n   发现 {len(issues)} 个问题:")
                for issue in issues[:10]:  # 最多显示 10 个
                    severity_icon = {
                        'error': '❌',
                        'warning': '⚠️',
                        'info': 'ℹ️',
                    }.get(issue['severity'], '•')
                    report_lines.append(
                        f"   {severity_icon} 行 {issue['line']}: {issue['message']}"
                    )
                if len(issues) > 10:
                    report_lines.append(f"   ... 还有 {len(issues) - 10} 个问题")

            # 列出建议
            suggestions = file_result.get('suggestions', [])
            if suggestions:
                report_lines.append(f"\n   优化建议:")
                for suggestion in suggestions:
                    report_lines.append(f"   {suggestion}")

        report_lines.append("\n" + "=" * 60)

        return "\n".join(report_lines)
