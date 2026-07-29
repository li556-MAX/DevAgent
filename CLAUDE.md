# DevAgent 项目指南

## 项目概述

DevAgent 是一个本地运行的 AI 开发助手，通过自然语言指令自动完成日常开发任务。

## 架构

四层分层架构：main.py → base/agent_base.py → skills/*.py → utils/ + config/

## 关键文件

- `main.py` — 程序入口，REPL 循环
- `base/agent_base.py` — Agent 核心调度（意图识别 + Skill 路由）
- `base/llm_client.py` — LLM 多模型封装（DeepSeek/Claude/通义千问）
- `config/settings.py` — 全局配置
- `utils/security.py` — 安全校验（沙箱 + 命令过滤 + 审计日志）

## 开发命令

```bash
# 运行程序
python main.py

# 运行测试
python -m unittest discover -s tests -v

# 代码格式化
python format.py
```

## 安全红线

- 所有终端命令必须通过 CommandFilter 检查
- 所有文件操作必须通过 Sandbox 路径检查
- .env、.git/config、.ssh 等敏感路径禁止访问
- rm -rf、format、shutdown 等危险命令禁止执行
