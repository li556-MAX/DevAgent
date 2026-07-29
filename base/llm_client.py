# -*- coding: utf-8 -*-
"""
大模型通用调用封装
兼容 DeepSeek / Claude / 通义千问，支持一键切换
无 API Key 时自动降级为本地关键词模式
"""

import os
import json
import urllib.request
import urllib.error
from typing import List, Dict, Any, Optional

from utils.logger import get_logger

logger = get_logger("devagent.llm")

# 模型提供商配置模板
PROVIDER_CONFIGS = {
    'deepseek': {
        'base_url': 'https://api.deepseek.com/v1',
        'model': 'deepseek-chat',
        'api_format': 'openai',  # 兼容 OpenAI 格式
    },
    'claude': {
        'base_url': 'https://api.anthropic.com/v1',
        'model': 'claude-sonnet-4-20250514',
        'api_format': 'anthropic',
    },
    'qianwen': {
        'base_url': 'https://dashscope.aliyuncs.com/compatible-mode/v1',
        'model': 'qwen-plus',
        'api_format': 'openai',  # 通义千问兼容 OpenAI 格式
    },
}


class LLMClient:
    """
    大模型统一调用客户端

    支持 DeepSeek / Claude / 通义千问三类模型，
    通过 .env 配置切换，无 API Key 时降级为本地模式。
    """

    def __init__(
        self,
        provider: str = None,
        api_key: str = None,
        base_url: str = None,
        model: str = None,
        temperature: float = None,
        max_tokens: int = None,
        timeout: int = None,
    ):
        """
        初始化 LLM 客户端

        Args:
            provider: 模型提供商 (deepseek/claude/qianwen)
            api_key: API 密钥
            base_url: API 基础地址
            model: 模型名称
            temperature: 生成温度
            max_tokens: 最大 token 数
            timeout: 请求超时时间
        """
        from config.settings import (
            LLM_PROVIDER, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL,
            LLM_TEMPERATURE, LLM_MAX_TOKENS, LLM_TIMEOUT,
        )

        self._provider = provider or LLM_PROVIDER
        self._api_key = api_key or LLM_API_KEY
        self._base_url = base_url or LLM_BASE_URL
        self._model = model or LLM_MODEL
        self._temperature = temperature if temperature is not None else LLM_TEMPERATURE
        self._max_tokens = max_tokens if max_tokens is not None else LLM_MAX_TOKENS
        self._timeout = timeout if timeout is not None else LLM_TIMEOUT

        # 确定 API 格式
        provider_config = PROVIDER_CONFIGS.get(self._provider, {})
        self._api_format = provider_config.get('api_format', 'openai')

        # 是否可用（有 API Key 才能调用远程模型）
        self._available = bool(self._api_key and self._api_key != 'your_api_key_here')

        if self._available:
            logger.info(f"LLM 客户端初始化: provider={self._provider}, model={self._model}")
        else:
            logger.info("LLM 客户端: 未配置 API Key，将使用本地关键词模式")

    @property
    def available(self) -> bool:
        """检查 LLM 是否可用"""
        return self._available

    @property
    def provider(self) -> str:
        return self._provider

    @property
    def model(self) -> str:
        return self._model

    def chat(self, messages: List[Dict[str, str]], system_prompt: str = None) -> Dict[str, Any]:
        """
        发送对话请求

        Args:
            messages: 消息列表，格式 [{"role": "user", "content": "..."}]
            system_prompt: 系统提示词

        Returns:
            Dict: {"success": bool, "content": str, "error": str}
        """
        if not self._available:
            return {'success': False, 'content': '', 'error': 'LLM 未配置 API Key'}

        try:
            if self._api_format == 'anthropic':
                return self._call_anthropic(messages, system_prompt)
            else:
                return self._call_openai(messages, system_prompt)
        except Exception as e:
            logger.error(f"LLM 调用失败: {e}")
            return {'success': False, 'content': '', 'error': str(e)}

    def chat_simple(self, prompt: str, system_prompt: str = None) -> str:
        """
        简化的对话接口（单轮）

        Args:
            prompt: 用户输入
            system_prompt: 系统提示词

        Returns:
            str: 模型回复内容，失败返回空字符串
        """
        messages = [{"role": "user", "content": prompt}]
        result = self.chat(messages, system_prompt)
        return result.get('content', '')

    def _call_openai(self, messages: List[Dict], system_prompt: str = None) -> Dict[str, Any]:
        """调用 OpenAI 兼容格式 API（DeepSeek / 通义千问）"""
        url = f"{self._base_url.rstrip('/')}/chat/completions"

        # 构建消息
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        payload = {
            "model": self._model,
            "messages": full_messages,
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }

        return self._send_request(url, payload, headers)

    def _call_anthropic(self, messages: List[Dict], system_prompt: str = None) -> Dict[str, Any]:
        """调用 Anthropic Claude API"""
        url = f"{self._base_url.rstrip('/')}/messages"

        payload = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "messages": messages,
        }
        if system_prompt:
            payload["system"] = system_prompt

        headers = {
            "Content-Type": "application/json",
            "x-api-key": self._api_key,
            "anthropic-version": "2023-06-01",
        }

        result = self._send_request(url, payload, headers)
        if result['success']:
            # Anthropic 返回格式适配
            try:
                data = json.loads(result['content'])
                content = data.get('content', [{}])[0].get('text', '')
                return {'success': True, 'content': content, 'error': ''}
            except (json.JSONDecodeError, IndexError, KeyError) as e:
                return {'success': False, 'content': '', 'error': f"解析响应失败: {e}"}
        return result

    def _send_request(self, url: str, payload: dict, headers: dict) -> Dict[str, Any]:
        """发送 HTTP 请求"""
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method='POST')

        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                body = resp.read().decode('utf-8')
                result = json.loads(body)

                # OpenAI 格式提取
                content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                return {'success': True, 'content': content, 'error': ''}

        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8', errors='ignore')
            logger.error(f"HTTP {e.code}: {error_body[:200]}")
            return {'success': False, 'content': '', 'error': f"HTTP {e.code}: {error_body[:200]}"}
        except urllib.error.URLError as e:
            return {'success': False, 'content': '', 'error': f"网络错误: {e.reason}"}
        except Exception as e:
            return {'success': False, 'content': '', 'error': str(e)}

    def switch_provider(self, provider: str):
        """
        切换模型提供商

        Args:
            provider: 提供商名称 (deepseek/claude/qianwen)
        """
        config = PROVIDER_CONFIGS.get(provider)
        if not config:
            raise ValueError(f"不支持的提供商: {provider}，可选: {list(PROVIDER_CONFIGS.keys())}")

        self._provider = provider
        self._base_url = config['base_url']
        self._model = config['model']
        self._api_format = config['api_format']
        logger.info(f"已切换到 {provider}: {self._model}")

    def get_status(self) -> Dict[str, Any]:
        """获取 LLM 客户端状态"""
        return {
            'available': self._available,
            'provider': self._provider,
            'model': self._model,
            'base_url': self._base_url,
            'api_format': self._api_format,
        }
