# -*- coding: utf-8 -*-
"""
DevAgent 程序入口
接收用户自然语言指令，调度 Agent 执行
"""

import os
import sys

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from base.agent_base import AgentBase
from base.llm_client import LLMClient
from skills import AVAILABLE_SKILLS
from config.settings import WELCOME_MESSAGE, PROMPT, VERSION, SECURITY_ENABLED, PERMISSION_LEVEL
from utils.logger import get_logger

logger = get_logger("devagent.main")


def print_banner():
    """打印欢迎横幅"""
    print(WELCOME_MESSAGE)
    if SECURITY_ENABLED:
        level_names = {'read_only': '只读', 'restricted': '受限', 'full': '完全'}
        print(f"[SECURITY] 安全策略已启用 | 权限级别: {level_names.get(PERMISSION_LEVEL, PERMISSION_LEVEL)}\n")


def print_response(response: dict):
    """
    格式化打印响应结果

    Args:
        response: Agent 返回的响应字典
    """
    if response.get('action') == 'quit':
        print(f"\n再见！")
        return

    response_type = response.get('type', '')
    message = response.get('message', '')

    if message:
        if response.get('success'):
            if response_type == 'help':
                print(message)
            elif response_type == 'warning':
                print(f"\n[WARN] {message}")
            elif response_type == 'info':
                print(f"\n[INFO] {message}")
            else:
                print(f"\n[OK] {message}")
        else:
            print(f"\n[ERROR] {message}")

    # 特殊数据格式化
    data = response.get('data')
    if data and isinstance(data, dict):
        # 文件内容
        if 'content' in data:
            print("\n" + "=" * 60)
            print(data['content'])
            print("=" * 60)

        # Git 状态
        if 'branch' in data and 'changes' in data:
            print("\n" + "=" * 60)
            print(f"分支: {data.get('branch', 'unknown')}")
            print(f"最新提交: {data.get('last_commit', '无')}")
            changes = data.get('changes', [])
            if changes:
                print(f"\n变更文件 ({len(changes)} 个):")
                for c in changes:
                    staged = "*" if c.get('staged') else " "
                    print(f"  {staged} [{c.get('status_code', '??')}] {c.get('path', '')}")
            else:
                print("\n工作区干净，没有变更")
            print("=" * 60)

        # 代码审查报告
        if 'score' in data and 'issues' in data:
            print(f"\n评分: {data.get('score', 0):.1f}/100")
            issues = data.get('issues', [])
            if issues:
                print(f"问题 ({len(issues)} 个):")
                for issue in issues[:10]:
                    sev = {'error': '[X]', 'warning': '[!]', 'info': '[i]'}.get(issue.get('severity', ''), '[-]')
                    print(f"  {sev} 行 {issue.get('line', '?')}: {issue.get('message', '')}")
                if len(issues) > 10:
                    print(f"  ... 还有 {len(issues) - 10} 个问题")

        # 批量结果
        if 'files' in data and 'average_score' in data:
            print(f"\n审查文件数: {data.get('total_files', 0)}")
            print(f"问题总数: {data.get('total_issues', 0)}")
            print(f"平均评分: {data.get('average_score', 0):.1f}/100")


def main():
    """主函数"""
    print_banner()

    # 初始化 LLM 客户端
    llm_client = LLMClient()
    llm_status = llm_client.get_status()
    if llm_status['available']:
        print(f"[LLM] 模型: {llm_status['provider']} / {llm_status['model']}")
    else:
        print("[LLM] 未配置 API Key，使用本地关键词模式（配置 .env 启用 AI 功能）")

    # 初始化 Skills
    skills = []
    for skill_cls in AVAILABLE_SKILLS:
        try:
            skill = skill_cls()
            # 为支持 LLM 的 Skill 注入客户端
            if hasattr(skill, 'set_llm'):
                skill.set_llm(llm_client)
            skills.append(skill)
        except Exception as e:
            logger.error(f"加载 Skill 失败 {skill_cls.__name__}: {e}")

    # 初始化 Agent
    agent = AgentBase(skills=skills, llm_client=llm_client)
    print(f"工作目录: {agent.cwd}")
    print(f"已加载 {len(skills)} 个技能模块\n")

    # 主循环
    while True:
        try:
            user_input = input(PROMPT).strip()
            if not user_input:
                continue

            response = agent.process(user_input)
            print_response(response)

            if response.get('action') == 'quit':
                break

        except KeyboardInterrupt:
            print("\n\n程序被中断，再见！")
            break
        except EOFError:
            print("\n\n输入结束，再见！")
            break
        except Exception as e:
            logger.error(f"未捕获异常: {e}", exc_info=True)
            print(f"\n[ERROR] 发生错误: {str(e)}")


if __name__ == '__main__':
    main()
