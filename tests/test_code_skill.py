# -*- coding: utf-8 -*-
"""
代码辅助 Skill 测试用例
"""

import os
import sys
import unittest
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.code_skill import CodeSkill


class TestCodeSkill(unittest.TestCase):
    """CodeSkill 测试"""

    def setUp(self):
        self.skill = CodeSkill()
        self.tmp_dir = tempfile.mkdtemp()
        try:
            from utils import security
            security.sandbox._allowed_dirs.append(self.tmp_dir)
        except Exception:
            pass

    def tearDown(self):
        import shutil
        try:
            from utils import security
            if self.tmp_dir in security.sandbox._allowed_dirs:
                security.sandbox._allowed_dirs.remove(self.tmp_dir)
        except Exception:
            pass
        if os.path.exists(self.tmp_dir):
            shutil.rmtree(self.tmp_dir)

    def test_can_handle(self):
        """测试意图识别"""
        self.assertTrue(self.skill.can_handle('code_review'))
        self.assertTrue(self.skill.can_handle('code_test'))
        self.assertTrue(self.skill.can_handle('code_comment'))
        self.assertTrue(self.skill.can_handle('code_refactor'))
        self.assertFalse(self.skill.can_handle('file_read'))

    def test_local_review(self):
        """测试本地代码审查"""
        test_file = os.path.join(self.tmp_dir, 'bad_code.py')
        with open(test_file, 'w') as f:
            f.write('try:\n    pass\nexcept:\n    pass\n')

        result = self.skill.execute('review', {'action': 'review', 'file_path': test_file})
        self.assertTrue(result['success'])
        self.assertIn('issues', result['data'])

    def test_no_file_specified(self):
        """测试未指定文件"""
        result = self.skill.execute('review', {'action': 'review'})
        self.assertFalse(result['success'])


if __name__ == '__main__':
    unittest.main()
