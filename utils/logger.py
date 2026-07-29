# -*- coding: utf-8 -*-
"""
全局日志模块
统一日志格式，支持文件持久化和控制台输出
所有 Agent 操作、文件修改、API 调用均记录
"""

import os
import logging
from datetime import datetime
from typing import Optional


# 日志目录
LOG_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs'
)

# 确保日志目录存在
os.makedirs(LOG_DIR, exist_ok=True)

# 全局 logger 缓存
_loggers = {}


def get_logger(name: str = "devagent", level: str = None) -> logging.Logger:
    """
    获取指定名称的 logger 实例

    Args:
        name: logger 名称，如 'devagent.agent'、'devagent.skill.git'
        level: 日志级别，默认从环境变量或 INFO

    Returns:
        logging.Logger: 配置好的 logger
    """
    if name in _loggers:
        return _loggers[name]

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # 避免重复添加 handler
    if logger.handlers:
        _loggers[name] = logger
        return logger

    # 日志级别
    if level is None:
        level = os.getenv("LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, level, logging.INFO)

    # 格式
    formatter = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 控制台 handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件 handler（按日期分文件）
    today = datetime.now().strftime('%Y-%m-%d')
    log_file = os.path.join(LOG_DIR, f'{today}.log')
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    _loggers[name] = logger
    return logger


def log_operation(action: str, target: str, result: str, details: str = ""):
    """
    记录操作日志（便捷函数）

    Args:
        action: 操作类型 (read/write/execute/push/block)
        target: 操作目标
        result: 结果 (success/blocked/error)
        details: 附加详情
    """
    logger = get_logger("devagent.operation")
    message = f"[{action}] {target} -> {result}"
    if details:
        message += f" | {details}"

    if result == 'success':
        logger.info(message)
    elif result == 'blocked':
        logger.warning(message)
    else:
        logger.error(message)
