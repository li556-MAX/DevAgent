# -*- coding: utf-8 -*-
"""
Agent 核心调度层
负责意图解析、参数提取、Skill 路由、任务执行
支持关键词匹配 + LLM 智能解析双模式
"""

import os
import re
from typing import Any, Dict, List, Optional, Tuple

from base.llm_client import LLMClient
from utils.logger import get_logger
from utils.security import audit_log, get_security_status

logger = get_logger("devagent.agent")


class AgentBase:
    """
    Agent 核心调度基类

    职责：
    - 解析用户自然语言指令（关键词匹配 + LLM）
    - 提取任务参数
    - 选择合适的 Skill 执行
    - 格式化返回结果
    """

    def __init__(self, skills: list = None, llm_client: LLMClient = None):
        """
        初始化 Agent

        Args:
            skills: Skill 实例列表
            llm_client: LLM 客户端实例
        """
        from config.settings import WORK_DIR

        self._skills = skills or []
        self._llm = llm_client or LLMClient()
        self._cwd = os.path.abspath(WORK_DIR)

        logger.info(f"Agent 初始化: {len(self._skills)} 个 Skill, LLM={'可用' if self._llm.available else '不可用'}")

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
        user_input = user_input.strip()
        if not user_input:
            return self._format_response(False, "请输入指令")

        # 识别意图和提取参数
        intent, params = self._parse_intent(user_input)

        # 特殊处理：退出
        if intent == 'quit':
            return {'action': 'quit', 'message': '再见！'}

        # 特殊处理：帮助
        if intent == 'help':
            return self._show_help()

        # 特殊处理：安全状态
        if intent == 'security_status':
            return self._show_security_status()

        # 特殊处理：审计日志
        if intent == 'audit_log':
            return self._show_audit_log(params)

        # 特殊处理：权限
        if intent == 'permission':
            return self._show_permission()

        # 选择 Skill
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
            logger.info(f"执行: intent={intent}, skill={skill.name}, params={params}")
            result = skill.execute(user_input, params)
            return result
        except Exception as e:
            logger.error(f"执行出错: {e}", exc_info=True)
            return self._format_response(False, f"执行出错: {str(e)}")

    def _parse_intent(self, user_input: str) -> Tuple[str, Dict[str, Any]]:
        """
        解析用户意图（关键词匹配 + LLM 辅助）

        Args:
            user_input: 用户输入

        Returns:
            Tuple: (意图, 参数字典)
        """
        from config.settings import INTENT_KEYWORDS

        user_input_lower = user_input.lower()

        # 优先匹配长关键词（避免 "提交并推送" 被 "提交" 截断）
        best_intent = None
        best_keyword_len = 0

        for intent, keywords in INTENT_KEYWORDS.items():
            for keyword in keywords:
                kw_lower = keyword.lower()
                if kw_lower in user_input_lower and len(kw_lower) > best_keyword_len:
                    best_intent = intent
                    best_keyword_len = len(kw_lower)

        if best_intent:
            params = self._extract_params(user_input, best_intent)
            return best_intent, params

        # 无匹配时默认为终端命令
        return 'cmd_execute', {'command': user_input}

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
            r'["\']([^"\']+)["\']',  # 引号包裹
            r'(?<!\w)(\.\w+)\b',     # 隐藏文件如 .env
            r'(\S+\.\w+)',           # 文件名含扩展名
            r'(\S+/\S+)',            # 含斜杠的路径
        ]
        for pattern in file_path_patterns:
            matches = re.findall(pattern, user_input)
            if matches:
                for match in matches:
                    if not any(kw in match.lower() for kw in ['help', 'quit', 'exit']):
                        params['file_path'] = match
                        break
                if 'file_path' in params:
                    break

        # 根据意图提取特定参数
        if intent == 'file_create':
            content_match = re.search(r'(?:写入|内容|content)[：:]\s*(.+)', user_input, re.IGNORECASE)
            if content_match:
                params['content'] = content_match.group(1)
            params['action'] = 'create'

        elif intent == 'file_read':
            params['action'] = 'read'

        elif intent == 'file_modify':
            params['action'] = 'modify'
            modify_match = re.search(r'(?:替换|replace)\s+(.+?)\s+(?:为|with|to)\s+(.+)', user_input, re.IGNORECASE)
            if modify_match:
                params['old_content'] = modify_match.group(1)
                params['new_content'] = modify_match.group(2)

        elif intent == 'file_list':
            params['action'] = 'list'
            pattern_match = re.search(r'(\*\.\w+)', user_input)
            if pattern_match:
                params['pattern'] = pattern_match.group(1)
            else:
                for ext_name, ext in [('py', '*.py'), ('js', '*.js'), ('ts', '*.ts')]:
                    if ext_name in user_input_lower:
                        params['pattern'] = ext
                        break
                if 'pattern' not in params:
                    params['pattern'] = '*'

        elif intent == 'file_search':
            keyword_match = re.search(r'(?:搜索|查找|grep|search)\s+(.+?)(?:\s+在|\s+目录|$)', user_input, re.IGNORECASE)
            if keyword_match:
                params['keyword'] = keyword_match.group(1)

        elif intent in ['git_status', 'git_commit', 'git_push', 'git_pull', 'git_branch', 'git_full', 'git_conflict']:
            params['action'] = intent.replace('git_', '')
            commit_match = re.search(r'(?:commit|提交)[：:]\s*(.+)', user_input, re.IGNORECASE)
            if commit_match:
                params['message'] = commit_match.group(1)
            branch_match = re.search(r'(?:分支|branch)\s+(\S+)', user_input, re.IGNORECASE)
            if branch_match:
                params['branch'] = branch_match.group(1)

        elif intent in ['cmd_execute', 'cmd_install', 'cmd_env']:
            params['action'] = intent.replace('cmd_', '')
            cmd_match = re.search(r'(?:执行|运行|run|exec)\s+(.+)', user_input, re.IGNORECASE)
            if cmd_match:
                params['command'] = cmd_match.group(1)
            elif intent == 'cmd_execute':
                params['command'] = user_input
            # 提取包名
            pkg_match = re.search(r'(?:安装|install)\s+(\S+)', user_input, re.IGNORECASE)
            if pkg_match:
                params['package'] = pkg_match.group(1)

        elif intent in ['code_review', 'code_test', 'code_comment', 'code_refactor']:
            params['action'] = intent.replace('code_', '')
            dir_match = re.search(r'(?:目录|directory|dir)\s+(\S+)', user_input, re.IGNORECASE)
            if dir_match:
                params['directory'] = dir_match.group(1)
            elif '所有' in user_input or 'all' in user_input_lower:
                params['directory'] = self._cwd
                for ext_name, ext in [('py', '*.py'), ('js', '*.js')]:
                    if ext_name in user_input_lower:
                        params['pattern'] = ext
                        break

        elif intent == 'generate_readme':
            params['action'] = 'generate'

        return params

    def _select_skill(self, intent: str) -> Optional[Any]:
        """根据意图选择合适的 Skill"""
        for skill in self._skills:
            if skill.can_handle(intent):
                return skill
        return None

    def _enrich_params(self, params: Dict[str, Any], intent: str) -> Dict[str, Any]:
        """补充默认参数"""
        if 'file_path' in params:
            fp = params['file_path']
            if not os.path.isabs(fp):
                params['file_path'] = os.path.join(self._cwd, fp)

        if 'directory' in params:
            d = params['directory']
            if not os.path.isabs(d):
                params['directory'] = os.path.join(self._cwd, d)
        elif intent in ['file_list', 'file_search']:
            params['directory'] = self._cwd

        return params

    def _format_response(self, success: bool, message: str, data: Any = None) -> Dict[str, Any]:
        """格式化响应"""
        result = {'success': success, 'message': message}
        if data is not None:
            result['data'] = data
        return result

    def _show_help(self) -> Dict[str, Any]:
        """显示帮助信息"""
        from config.settings import HELP_MESSAGE
        return {'success': True, 'message': HELP_MESSAGE, 'type': 'help'}

    def _show_security_status(self) -> Dict[str, Any]:
        """显示安全状态"""
        status = get_security_status()
        level_names = {'read_only': '只读', 'restricted': '受限', 'full': '完全'}
        msg = (
            f"安全策略: {'启用' if status['enabled'] else '禁用'}\n"
            f"权限级别: {level_names.get(status['permission_level'], status['permission_level'])}\n"
            f"沙箱目录: {', '.join(status['sandbox_dirs'])}\n"
            f"审计日志: {'启用' if status['audit_log_enabled'] else '禁用'}"
        )
        return {'success': True, 'message': msg, 'type': 'info', 'data': status}

    def _show_audit_log(self, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """显示审计日志"""
        count = 20
        if params and 'count' in params:
            try:
                count = int(params['count'])
            except (ValueError, TypeError):
                pass
        logs = audit_log.get_recent_logs(count)
        if not logs:
            msg = "审计日志为空"
        else:
            msg = f"最近 {len(logs)} 条审计日志:\n\n" + '\n'.join(logs)
        return {'success': True, 'message': msg, 'type': 'info', 'data': {'logs': logs}}

    def _show_permission(self) -> Dict[str, Any]:
        """显示权限级别"""
        from config.settings import PERMISSION_LEVEL
        desc_map = {
            'read_only': '只读模式 - 仅可读取文件和查看状态',
            'restricted': '受限模式 - 可读写沙箱内文件，受限终端命令',
            'full': '完全模式 - 所有操作可用，仅拦截极高危命令',
        }
        msg = f"权限级别: {PERMISSION_LEVEL}\n{desc_map.get(PERMISSION_LEVEL, '未知')}"
        return {'success': True, 'message': msg, 'type': 'info'}

    def get_available_skills(self) -> List[Dict[str, str]]:
        """获取所有可用 Skill 信息"""
        return [{'name': s.name, 'description': s.description} for s in self._skills]

    def get_llm_status(self) -> Dict[str, Any]:
        """获取 LLM 状态"""
        return self._llm.get_status()
