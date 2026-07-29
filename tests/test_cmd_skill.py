# -*- coding: utf-8 -*-
"""
终端命令 Skill 测试用例
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.cmd_skill import CmdSkill


class TestCmdSkill(unittest.TestCase):
    """CmdSkill 测试"""

    def setUp(self):
        self.skill = CmdSkill()

    def test_can_handle(self):
        """测试意图识别"""
        self.assertTrue(self.skill.can_handle('cmd_execute'))
        self.assertTrue(self.skill.can_handle('cmd_install'))
        self.assertTrue(self.skill.can_handle('cmd_env'))
        self.assertFalse(self.skill.can_handle('file_read'))

    def test_safe_command(self):
        """测试安全命令执行"""
        result = self.skill.execute('execute', {'action': 'execute', 'command': 'echo hello'})
        self.assertTrue(result['success'])

    def test_blocked_command(self):
        """测试危险命令拦截"""
        result = self.skill.execute('execute', {'action': 'execute', 'command': 'rm -rf /'})
        self.assertFalse(result['success'])
        self.assertIn('拦截', result['message'])

    def test_empty_command(self):
        """测试空命令"""
        result = self.skill.execute('execute', {'action': 'execute', 'command': ''})
        self.assertFalse(result['success'])

    def test_check_environment(self):
        """测试环境检测"""
        result = self.skill.execute('env', {'action': 'env'})
        self.assertTrue(result['success'])
        self.assertIn('Python', result['message'])


if __name__ == '__main__':
    unittest.main()
