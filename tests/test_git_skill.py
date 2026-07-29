# -*- coding: utf-8 -*-
"""
Git Skill 测试用例
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.git_skill import GitSkill


class TestGitSkill(unittest.TestCase):
    """GitSkill 测试"""

    def setUp(self):
        self.skill = GitSkill()

    def test_can_handle(self):
        """测试意图识别"""
        self.assertTrue(self.skill.can_handle('git_status'))
        self.assertTrue(self.skill.can_handle('git_commit'))
        self.assertTrue(self.skill.can_handle('git_push'))
        self.assertTrue(self.skill.can_handle('git_pull'))
        self.assertTrue(self.skill.can_handle('git_branch'))
        self.assertFalse(self.skill.can_handle('file_read'))

    def test_generate_commit_message(self):
        """测试 commit 信息生成"""
        changes = [
            {'path': 'app.py', 'status_code': 'M'},
        ]
        msg = self.skill._generate_commit_message(changes)
        self.assertIn('fix', msg)

    def test_generate_commit_message_new_file(self):
        """测试新文件 commit 信息"""
        changes = [
            {'path': 'new_feature.py', 'status_code': 'A'},
        ]
        msg = self.skill._generate_commit_message(changes)
        self.assertIn('feat', msg)

    def test_generate_commit_message_docs(self):
        """测试文档 commit 信息"""
        changes = [
            {'path': 'README.md', 'status_code': 'M'},
        ]
        msg = self.skill._generate_commit_message(changes)
        self.assertIn('docs', msg)


if __name__ == '__main__':
    unittest.main()
