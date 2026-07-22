# -*- coding: utf-8 -*-
"""
Skills 模块初始化
导出所有可用的 Skill 类
"""

from .base_skill import BaseSkill
from .file_skill import FileSkill
from .git_skill import GitSkill
from .terminal_skill import TerminalSkill
from .code_review_skill import CodeReviewSkill

# 所有可用的 Skill 列表
AVAILABLE_SKILLS = [
    FileSkill,
    GitSkill,
    TerminalSkill,
    CodeReviewSkill,
]

__all__ = [
    'BaseSkill',
    'FileSkill',
    'GitSkill',
    'TerminalSkill',
    'CodeReviewSkill',
    'AVAILABLE_SKILLS',
]
