# -*- coding: utf-8 -*-
"""
文件操作 Skill 测试用例
"""

import os
import sys
import unittest
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.file_skill import FileSkill


class TestFileSkill(unittest.TestCase):
    """FileSkill 测试"""

    def setUp(self):
        import unittest.mock as mock
        self.skill = FileSkill()
        self.tmp_dir = tempfile.mkdtemp()
        # 临时扩展沙箱目录以包含测试临时目录
        self._orig_check = None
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
        self.assertTrue(self.skill.can_handle('file_read'))
        self.assertTrue(self.skill.can_handle('file_create'))
        self.assertTrue(self.skill.can_handle('file_list'))
        self.assertFalse(self.skill.can_handle('git_status'))

    def test_create_and_read(self):
        """测试创建和读取文件"""
        fp = os.path.join(self.tmp_dir, 'test.txt')
        result = self.skill.execute('create', {'action': 'create', 'file_path': fp, 'content': 'hello'})
        self.assertTrue(result['success'])

        result = self.skill.execute('read', {'action': 'read', 'file_path': fp})
        self.assertTrue(result['success'])
        self.assertIn('hello', result['data']['content'])

    def test_list_files(self):
        """测试列出文件"""
        # 创建测试文件
        for name in ['a.py', 'b.py', 'c.txt']:
            with open(os.path.join(self.tmp_dir, name), 'w') as f:
                f.write('test')

        result = self.skill.execute('list', {'action': 'list', 'pattern': '*.py', 'directory': self.tmp_dir})
        self.assertTrue(result['success'])
        self.assertEqual(result['data']['count'], 2)

    def test_modify_file(self):
        """测试修改文件"""
        fp = os.path.join(self.tmp_dir, 'mod.txt')
        with open(fp, 'w') as f:
            f.write('old content')

        result = self.skill.execute('modify', {
            'action': 'modify', 'file_path': fp,
            'old_content': 'old', 'new_content': 'new',
        })
        self.assertTrue(result['success'])

        with open(fp, 'r') as f:
            self.assertEqual(f.read(), 'new content')

    def test_read_nonexistent(self):
        """测试读取不存在的文件"""
        result = self.skill.execute('read', {'action': 'read', 'file_path': '/nonexistent/file.txt'})
        self.assertFalse(result['success'])


if __name__ == '__main__':
    unittest.main()
