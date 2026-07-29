# -*- coding: utf-8 -*-
"""
Skills 功能工具层
每个 Skill 独立文件，解耦可插拔
"""

from base.skill_base import BaseSkill
from .file_skill import FileSkill
from .git_skill import GitSkill
from .cmd_skill import CmdSkill
from .code_skill import CodeSkill
from .readme_skill import ReadmeSkill

# 所有可用 Skill 列表（注册顺序影响匹配优先级）
AVAILABLE_SKILLS = [
    FileSkill,
    GitSkill,
    CmdSkill,
    CodeSkill,
    ReadmeSkill,
]

__all__ = [
    'BaseSkill', 'FileSkill', 'GitSkill', 'CmdSkill',
    'CodeSkill', 'ReadmeSkill', 'AVAILABLE_SKILLS',
]
