# -*- coding: utf-8 -*-
"""
.env 配置文件加载器
支持从项目根目录的 .env 文件读取环境变量
"""

import os
from typing import Dict, Optional


def load_env(env_path: str = None) -> Dict[str, str]:
    """
    加载 .env 文件中的环境变量到 os.environ

    Args:
        env_path: .env 文件路径，默认为项目根目录下的 .env

    Returns:
        Dict[str, str]: 加载的键值对字典
    """
    if env_path is None:
        # 查找项目根目录的 .env
        current = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env_path = os.path.join(current, '.env')

    loaded = {}

    if not os.path.exists(env_path):
        return loaded

    try:
        with open(env_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()

                # 跳过空行和注释
                if not line or line.startswith('#'):
                    continue

                # 解析 KEY=VALUE 格式
                if '=' not in line:
                    continue

                key, _, value = line.partition('=')
                key = key.strip()
                value = value.strip()

                # 去除引号
                if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                    value = value[1:-1]

                # 设置环境变量（不覆盖已存在的）
                if key and key not in os.environ:
                    os.environ[key] = value
                    loaded[key] = value

    except Exception as e:
        print(f"[WARNING] 加载 .env 文件失败: {e}")

    return loaded


def generate_env_example(output_path: str = None) -> str:
    """
    生成 .env.example 模板文件

    Args:
        output_path: 输出路径，默认为项目根目录

    Returns:
        str: 生成的文件路径
    """
    if output_path is None:
        current = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        output_path = os.path.join(current, '.env.example')

    template = """# DevAgent 配置文件
# 复制此文件为 .env 并填写实际值
# cp .env.example .env

# ==================== LLM 模型配置 ====================
# 支持的 provider: deepseek / claude / qianwen
LLM_PROVIDER=deepseek

# API 密钥（必填，从对应平台获取）
LLM_API_KEY=your_api_key_here

# API 基础地址
# DeepSeek: https://api.deepseek.com/v1
# Claude:   https://api.anthropic.com/v1
# 通义千问: https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_BASE_URL=https://api.deepseek.com/v1

# 模型名称
# DeepSeek: deepseek-chat
# Claude:   claude-sonnet-4-20250514
# 通义千问: qwen-plus
LLM_MODEL=deepseek-chat

# 模型参数
LLM_TEMPERATURE=0.3
LLM_MAX_TOKENS=4096
LLM_TIMEOUT=60

# ==================== 工作目录配置 ====================
# Agent 默认工作目录（留空则为项目根目录）
WORK_DIR=

# ==================== 终端命令配置 ====================
COMMAND_TIMEOUT=30

# ==================== 安全配置 ====================
# 是否启用安全策略（true/false）
SECURITY_ENABLED=true

# 权限级别: read_only / restricted / full
PERMISSION_LEVEL=restricted

# 被禁止的命令关键词（逗号分隔）
BLOCKED_COMMANDS=rm -rf /,rm -rf /*,del /s /q,format c:,shutdown,reboot

# ==================== 日志配置 ====================
LOG_LEVEL=INFO
"""

    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(template)
        return output_path
    except Exception as e:
        print(f"[ERROR] 生成 .env.example 失败: {e}")
        return ""
