# -*- coding: utf-8 -*-
"""
Agent 核心调度测试用例
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from base.agent_base import AgentBase
from base.llm_client import LLMClient
from skills import AVAILABLE_SKILLS


class TestAgent(unittest.TestCase):
    """AgentBase 测试"""

    def setUp(self):
        llm = LLMClient()  # 无 API Key，本地模式
        skills = [cls() for cls in AVAILABLE_SKILLS]
        self.agent = AgentBase(skills=skills, llm_client=llm)

    def test_help(self):
        """测试帮助命令"""
        result = self.agent.process('help')
        self.assertTrue(result['success'])
        self.assertIn('使用帮助', result['message'])

    def test_quit(self):
        """测试退出命令"""
        result = self.agent.process('quit')
        self.assertEqual(result.get('action'), 'quit')

    def test_empty_input(self):
        """测试空输入"""
        result = self.agent.process('')
        self.assertFalse(result['success'])

    def test_security_status(self):
        """测试安全状态"""
        result = self.agent.process('安全状态')
        self.assertTrue(result['success'])

    def test_unknown_command(self):
        """测试未知命令"""
        result = self.agent.process('xyz_unknown_command_12345')
        # 应该被路由到 cmd_execute
        self.assertIsNotNone(result)

    def test_get_available_skills(self):
        """测试获取技能列表"""
        skills = self.agent.get_available_skills()
        self.assertTrue(len(skills) > 0)
        self.assertIn('name', skills[0])


if __name__ == '__main__':
    unittest.main()
