# -*- coding: utf-8 -*-
"""
Agent 核心调度层
负责解析用户指令、自主选择对应的 Skill 执行任务
"""

import os
import re
from typing import Any, Dict, List, Optional, Tuple

from skills import AVAILABLE_SKILLS
from config import INTENT_KEYWORDS, RESPONSE_TEMPLATES


class Agent:
    """
    Agent 核心调度类

    职责：
    - 解析用户自然语言指令
    - 识别用户意图
    - 选择合适的 Skill 执行任务
    - 格式化返回结果
    """

    def __init__(self):
        """初始化 Agent"""
        # 初始化所有可用的 Skill
        self._skills = [skill() for skill in AVAILABLE_SKILLS]

        # 当前工作目录
        self._cwd = os.getcwd()

    @property
    def cwd(self) -> str:
        """获取当前工作目录"""
        return self._cwd

    @cwd.setter
    def cwd(self, path: str):
        """设置当前工作目录"""
        if os.path.isdir(path):
            self._cwd = os.path.abspath(path)
        else:
            raise ValueError(f"目录不存在: {path}")

    def process(self, user_input: str) -> Dict[str, Any]:
        """
        处理用户输入

        Args:
            user_input: 用户输入的自然语言指令

        Returns:
            Dict: 处理结果
        """
        # 清理输入
        user_input = user_input.strip()
        if not user_input:
            return self._format_response(False, "请输入指令")

        # 识别意图和提取参数
        intent, params = self._parse_intent(user_input)

        # 特殊处理：退出指令
        if intent == 'quit':
            return {'action': 'quit', 'message': '再见！'}

        # 特殊处理：帮助指令
        if intent == 'help':
            return self._show_help()

        # 选择合适的 Skill
        skill = self._select_skill(intent)
        if not skill:
            return self._format_response(
                False,
                f"无法识别指令: {user_input}\n输入 'help' 查看可用指令"
            )

        # 补充默认参数
        params = self._enrich_params(params, intent)

        # 执行任务
        try:
            result = skill.execute(user_input, params)
            return result
        except Exception as e:
            return self._format_response(False, f"执行出错: {str(e)}")

    def _parse_intent(self, user_input: str) -> Tuple[str, Dict[str, Any]]:
        """
        解析用户意图

        Args:
            user_input: 用户输入

        Returns:
            Tuple: (意图, 参数字典)
        """
        user_input_lower = user_input.lower()
        params = {}

        # 遍历意图关键词匹配
        for intent, keywords in INTENT_KEYWORDS.items():
            for keyword in keywords:
                if keyword.lower() in user_input_lower:
                    # 提取参数
                    params = self._extract_params(user_input, intent)
                    return intent, params

        # 默认尝试作为终端命令处理
        return 'terminal', {'command': user_input}

    def _extract_params(self, user_input: str, intent: str) -> Dict[str, Any]:
        """
        从用户输入中提取参数

        Args:
            user_input: 用户输入
            intent: 识别出的意图

        Returns:
            Dict: 参数字典
        """
        params = {}
        user_input_lower = user_input.lower()

        # 提取文件路径
        file_path_patterns = [
            r'["\']([^"\']+)["\']',  # 引号包裹的路径
            r'(\S+\.\w+)',           # 文件名（含扩展名）
            r'(\S+/\S+)',            # 路径（含斜杠）
        ]

        for pattern in file_path_patterns:
            matches = re.findall(pattern, user_input)
            if matches:
                # 过滤掉关键词本身
                for match in matches:
                    if not any(kw in match.lower() for kw in ['help', 'quit', 'exit']):
                        params['file_path'] = match
                        break
                if 'file_path' in params:
                    break

        # 根据意图类型提取特定参数
        if intent == 'file_create':
            # 尝试提取要写入的内容
            content_match = re.search(r'(?:写入|内容|content)[：:]\s*(.+)', user_input, re.IGNORECASE)
            if content_match:
                params['content'] = content_match.group(1)
            params['action'] = 'create'

        elif intent == 'file_read':
            params['action'] = 'read'

        elif intent == 'file_modify':
            params['action'] = 'modify'
            # 尝试提取替换内容
            modify_match = re.search(r'(?:替换|replace)\s+(.+?)\s+(?:为|with|to)\s+(.+)', user_input, re.IGNORECASE)
            if modify_match:
                params['old_content'] = modify_match.group(1)
                params['new_content'] = modify_match.group(2)

        elif intent == 'file_list':
            params['action'] = 'list'
            # 提取文件模式
            pattern_match = re.search(r'(\*\.\w+)', user_input)
            if pattern_match:
                params['pattern'] = pattern_match.group(1)
            else:
                # 尝试从关键词推断
                if 'py' in user_input_lower:
                    params['pattern'] = '*.py'
                elif 'js' in user_input_lower:
                    params['pattern'] = '*.js'
                elif 'ts' in user_input_lower:
                    params['pattern'] = '*.ts'
                else:
                    params['pattern'] = '*'

        elif intent in ['git_status', 'git_commit', 'git_push', 'git_full']:
            params['action'] = intent.replace('git_', '')
            # 提取自定义 commit 信息
            commit_match = re.search(r'(?:commit|提交)[：:]\s*(.+)', user_input, re.IGNORECASE)
            if commit_match:
                params['message'] = commit_match.group(1)

        elif intent == 'terminal':
            # 提取命令
            cmd_match = re.search(r'(?:执行|运行|run|exec)\s+(.+)', user_input, re.IGNORECASE)
            if cmd_match:
                params['command'] = cmd_match.group(1)
            else:
                # 尝试直接作为命令
                params['command'] = user_input

        elif intent == 'code_review':
            # 检查是否是目录审查
            dir_match = re.search(r'(?:目录|directory|dir)\s+(\S+)', user_input, re.IGNORECASE)
            if dir_match:
                params['directory'] = dir_match.group(1)
                params['pattern'] = '*.py'
            # 检查批量文件审查
            elif '所有' in user_input or 'all' in user_input_lower:
                params['directory'] = self._cwd
                if 'py' in user_input_lower:
                    params['pattern'] = '*.py'
                elif 'js' in user_input_lower:
                    params['pattern'] = '*.js'

        return params

    def _select_skill(self, intent: str) -> Optional[Any]:
        """
        根据意图选择合适的 Skill

        Args:
            intent: 用户意图

        Returns:
            Optional: 匹配的 Skill 实例，如果没有则返回 None
        """
        for skill in self._skills:
            if skill.can_handle(intent):
                return skill
        return None

    def _enrich_params(self, params: Dict[str, Any], intent: str) -> Dict[str, Any]:
        """
        补充默认参数

        Args:
            params: 原始参数
            intent: 意图

        Returns:
            Dict: 补充后的参数
        """
        # 处理文件路径
        if 'file_path' in params:
            file_path = params['file_path']
            # 如果是相对路径，转换为绝对路径
            if not os.path.isabs(file_path):
                params['file_path'] = os.path.join(self._cwd, file_path)

        # 处理目录路径
        if 'directory' in params:
            directory = params['directory']
            if not os.path.isabs(directory):
                params['directory'] = os.path.join(self._cwd, directory)
        elif intent in ['file_list']:
            params['directory'] = self._cwd

        return params

    def _format_response(self, success: bool, message: str, data: Any = None) -> Dict[str, Any]:
        """
        格式化响应

        Args:
            success: 是否成功
            message: 消息
            data: 数据

        Returns:
            Dict: 格式化的响应
        """
        result = {
            'success': success,
            'message': message,
        }
        if data is not None:
            result['data'] = data
        return result

    def _show_help(self) -> Dict[str, Any]:
        """
        显示帮助信息

        Returns:
            Dict: 包含帮助信息的响应
        """
        from config import HELP_MESSAGE
        return {
            'success': True,
            'message': HELP_MESSAGE,
            'type': 'help',
        }

    def get_available_skills(self) -> List[Dict[str, str]]:
        """
        获取所有可用的 Skill 信息

        Returns:
            List: Skill 信息列表
        """
        return [
            {
                'name': skill.name,
                'description': skill.description,
            }
            for skill in self._skills
        ]
