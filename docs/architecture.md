# DevAgent 架构设计文档

## 分层架构

DevAgent 采用四层分层架构，每层职责清晰，依赖单向向下。

```
┌─────────────────────────────────────────────────┐
│                 用户交互层 (main.py)              │
│           命令行 REPL + 格式化输出                 │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────┐
│              Agent 调度层 (base/agent_base.py)    │
│    意图识别 → 参数提取 → Skill 路由 → 结果格式化   │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────┐
│              Skill 功能层 (skills/*.py)           │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐    │
│  │ 文件   │ │ Git    │ │ 终端   │ │ LLM    │    │
│  │ Skill  │ │ Skill  │ │ Skill  │ │ Skill  │    │
│  └────────┘ └────────┘ └────────┘ └────────┘    │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────┐
│              基础设施层 (utils/ + config/)         │
│  安全校验 | 日志记录 | 文件工具 | 配置管理 | LLM   │
└─────────────────────────────────────────────────┘
```

## 模块调用关系

```
main.py
  ├── config.settings        (配置读取)
  ├── base.agent_base        (Agent 核心)
  │     ├── base.llm_client  (LLM 调用)
  │     ├── utils.security   (安全检查)
  │     └── utils.logger     (日志记录)
  └── skills.*               (各 Skill)
        ├── base.skill_base  (Skill 父类)
        ├── utils.security   (路径/命令检查)
        ├── utils.file_helper(文件操作)
        └── base.llm_client  (LLM 调用，仅 CodeSkill/ReadmeSkill)
```

## 数据流

```
用户输入 "读取 config.py"
    │
    ▼
Agent._parse_intent()
    │ 关键词匹配 → intent='file_read'
    │ 正则提取   → params={'file_path': 'config.py'}
    ▼
Agent._select_skill()
    │ FileSkill.can_handle('file_read') → True
    ▼
Agent._enrich_params()
    │ 相对路径转绝对路径
    ▼
FileSkill.execute()
    │ check_file_access() → 安全检查通过
    │ FileHelper.read_file() → 读取内容
    │ audit_log.log_success() → 记录日志
    ▼
格式化输出 → 控制台显示
```

## 安全架构

### 路径沙箱 (Sandbox)
- 所有文件操作必须通过 `is_allowed_path()` 检查
- 路径规范化防止 `../` 目录穿越
- 敏感文件（.env, .git/config, .ssh）禁止访问

### 命令过滤 (CommandFilter)
- 20+ 危险命令正则模式（rm -rf, format, shutdown 等）
- 自定义黑名单支持
- 管道注入检测

### 审计日志 (AuditLog)
- 所有操作记录到 `logs/audit.log`
- 包含时间、操作类型、目标、结果
- 支持查询最近 N 条记录

## LLM 集成架构

```
LLMClient (统一接口)
    ├── DeepSeek  (OpenAI 兼容格式)
    ├── Claude    (Anthropic 格式)
    └── 通义千问   (OpenAI 兼容格式)

无 API Key → 自动降级为本地关键词模式
```

## 扩展点

| 扩展点 | 方式 |
|--------|------|
| 新增 Skill | 继承 BaseSkill，注册到 AVAILABLE_SKILLS |
| 新增 LLM | 在 PROVIDER_CONFIGS 添加配置模板 |
| 新增安全规则 | 在 CommandFilter.DANGEROUS_PATTERNS 添加正则 |
| 新增意图 | 在 INTENT_KEYWORDS 添加关键词映射 |
