# -*- coding: utf-8 -*-
"""
Skill 基类
定义所有 Skill 的抽象接口规范
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class BaseSkill(ABC):
    """
    Skill 抽象基类

    所有功能 Skill 必须继承此基类并实现抽象方法
    提供统一的接口规范，确保 Skill 可插拔扩展
    """

    def __init__(self):
        """初始化 Skill"""
        self._name = self.__class__.__name__
        self._description = "基础 Skill"

    @property
    def name(self) -> str:
        """获取 Skill 名称"""
        return self._name

    @property
    def description(self) -> str:
        """获取 Skill 描述"""
        return self._description

    @abstractmethod
    def can_handle(self, intent: str, params: Dict[str, Any] = None) -> bool:
        """
        判断当前 Skill 是否能处理该意图

        Args:
            intent: 识别出的用户意图
            params: 任务参数（可选）

        Returns:
            bool: 是否能处理该任务
        """
        pass

    @abstractmethod
    def execute(self, task: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        执行 Skill 任务

        Args:
            task: 原始任务描述
            params: 任务参数（可选）

        Returns:
            Dict: 执行结果，包含以下字段：
                - success: bool 是否成功
                - message: str 结果消息
                - data: Any 返回数据（可选）
        """
        pass

    def _success(self, message: str, data: Any = None) -> Dict[str, Any]:
        """
        构造成功响应

        Args:
            message: 成功消息
            data: 返回数据

        Returns:
            Dict: 标准化成功响应
        """
        result = {
            'success': True,
            'message': message,
        }
        if data is not None:
            result['data'] = data
        return result

    def _error(self, message: str, data: Any = None) -> Dict[str, Any]:
        """
        构造错误响应

        Args:
            message: 错误消息
            data: 错误详情（可选）

        Returns:
            Dict: 标准化错误响应
        """
        result = {
            'success': False,
            'message': message,
        }
        if data is not None:
            result['data'] = data
        return result

    def _info(self, message: str, data: Any = None) -> Dict[str, Any]:
        """
        构造信息响应

        Args:
            message: 信息消息
            data: 附加数据

        Returns:
            Dict: 标准化信息响应
        """
        result = {
            'success': True,
            'message': message,
            'type': 'info',
        }
        if data is not None:
            result['data'] = data
        return result

    def __str__(self) -> str:
        """字符串表示"""
        return f"{self._name}: {self._description}"

    def __repr__(self) -> str:
        """开发者字符串表示"""
        return f"<{self._name}>"
