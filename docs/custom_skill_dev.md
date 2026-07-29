# 自定义 Skill 开发教程

本教程指导你为 DevAgent 新增一个自定义 Skill 工具。

## 1. 创建 Skill 文件

在 `skills/` 目录下创建新文件，如 `deploy_skill.py`：

```python
# -*- coding: utf-8 -*-
"""
部署 Skill
提供项目部署功能
"""

from typing import Any, Dict
from base.skill_base import BaseSkill
from utils.logger import get_logger

logger = get_logger("devagent.skill.deploy")


class DeploySkill(BaseSkill):
    """部署 Skill"""

    def __init__(self):
        super().__init__()
        self._name = "DeploySkill"
        self._description = "项目部署：一键部署到服务器"

    def can_handle(self, intent: str, params: Dict[str, Any] = None) -> bool:
        """判断是否能处理该意图"""
        return intent in ['deploy_start', 'deploy_status', 'deploy_rollback']

    def execute(self, task: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """执行部署任务"""
        if params is None:
            params = {}

        action = params.get('action', 'start')

        if action == 'start':
            return self._deploy_start(params)
        elif action == 'status':
            return self._deploy_status()
        elif action == 'rollback':
            return self._deploy_rollback(params)
        else:
            return self._error(f"不支持的操作: {action}")

    def _deploy_start(self, params: dict) -> Dict[str, Any]:
        """执行部署"""
        target = params.get('target', 'production')
        logger.info(f"开始部署到 {target}")

        # 你的部署逻辑
        # ...

        return self._success(f"部署成功: {target}", {'target': target})

    def _deploy_status(self) -> Dict[str, Any]:
        """查看部署状态"""
        return self._success("部署状态正常", {})

    def _deploy_rollback(self, params: dict) -> Dict[str, Any]:
        """回滚部署"""
        version = params.get('version', 'latest')
        return self._success(f"已回滚到 {version}", {})
```

## 2. 注册 Skill

编辑 `skills/__init__.py`，添加导入和注册：

```python
from .deploy_skill import DeploySkill  # 新增

AVAILABLE_SKILLS = [
    FileSkill,
    GitSkill,
    CmdSkill,
    CodeSkill,
    ReadmeSkill,
    DeploySkill,  # 新增
]
```

## 3. 添加意图关键词

编辑 `config/settings.py` 的 `INTENT_KEYWORDS`：

```python
INTENT_KEYWORDS = {
    # ... 现有意图 ...
    'deploy_start': ['部署', 'deploy', '发布', '上线'],
    'deploy_status': ['部署状态', '查看部署'],
    'deploy_rollback': ['回滚', 'rollback'],
}
```

## 4. 更新帮助信息

编辑 `config/settings.py` 的 `HELP_MESSAGE`，添加新 Skill 的使用说明。

## 5. 测试

```bash
# 运行测试
python -m unittest discover -s tests -v

# 手动测试
python main.py
DevAgent> 部署到生产环境
```

## Skill 开发规范

### 必须实现的方法

| 方法 | 说明 |
|------|------|
| `can_handle(intent, params)` | 返回 True/False，判断是否处理该意图 |
| `execute(task, params)` | 执行任务，返回标准响应字典 |

### 响应格式

```python
# 成功
{'success': True, 'message': '操作成功', 'data': {...}}

# 失败
{'success': False, 'message': '错误信息'}

# 信息
{'success': True, 'message': '提示信息', 'type': 'info'}

# 警告
{'success': True, 'message': '警告信息', 'type': 'warning'}
```

### 使用工具类

```python
# 安全检查
from utils.security import check_file_access, check_command_safety, audit_log

# 文件操作
from utils.file_helper import FileHelper

# 日志
from utils.logger import get_logger

# LLM 调用（可选）
from base.llm_client import LLMClient
```

### 安全规范

1. 文件操作前必须调用 `check_file_access()`
2. 命令执行前必须调用 `check_command_safety()`
3. 所有操作结果记录到 `audit_log`
4. 不要绕过安全检查直接操作文件系统
