# -*- coding: utf-8 -*-
"""
DevAgent 程序入口
提供交互式命令行界面
"""

import os
import sys

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent import Agent
from config import WELCOME_MESSAGE, PROMPT, VERSION


def print_banner():
    """打印欢迎横幅"""
    print(WELCOME_MESSAGE)


def print_response(response: dict):
    """
    格式化打印响应结果

    Args:
        response: Agent 返回的响应字典
    """
    # 检查是否是退出指令
    if response.get('action') == 'quit':
        print(f"\n👋 {response.get('message', '再见！')}")
        return

    # 获取响应类型
    response_type = response.get('type', '')

    # 打印消息
    message = response.get('message', '')
    if message:
        # 根据成功状态添加图标
        if response.get('success'):
            if response_type == 'help':
                print(message)
            elif response_type == 'warning':
                print(f"\n⚠️ {message}")
            elif response_type == 'info':
                print(f"\nℹ️ {message}")
            else:
                print(f"\n✅ {message}")
        else:
            print(f"\n❌ {message}")

    # 打印数据（如果有）
    data = response.get('data')
    if data and isinstance(data, dict):
        # 对于某些类型的数据，进行特殊格式化
        if 'content' in data:
            print("\n" + "=" * 60)
            print(data['content'])
            print("=" * 60)

        # Git 状态特殊处理
        if 'branch' in data and 'changes' in data:
            print("\n" + "=" * 60)
            print(f"🔀 分支: {data.get('branch', 'unknown')}")
            print(f"📝 最新提交: {data.get('last_commit', '无')}")

            changes = data.get('changes', [])
            if changes:
                print(f"\n📊 变更文件 ({len(changes)} 个):")
                for change in changes:
                    status = change.get('status_code', '??')
                    staged = "📌" if change.get('staged') else "  "
                    print(f"  {staged} [{status}] {change.get('path', '')}")
            else:
                print("\n✨ 工作区干净，没有变更")
            print("=" * 60)

        # 代码审查报告特殊处理
        if 'files' in data and 'average_score' in data:
            print("\n" + "=" * 60)
            print("📊 代码审查报告")
            print(f"📁 审查文件数: {data.get('total_files', 0)}")
            print(f"⚠️ 问题总数: {data.get('total_issues', 0)}")
            print(f"📈 平均评分: {data.get('average_score', 0):.1f}/100")

            for file_result in data.get('files', []):
                if file_result.get('success'):
                    print(f"\n📄 {file_result['file']}")
                    print(f"   评分: {file_result.get('score', 0):.1f}/100")

                    issues = file_result.get('issues', [])
                    if issues:
                        print(f"   发现 {len(issues)} 个问题:")
                        for issue in issues[:5]:  # 只显示前5个
                            severity_icon = {
                                'error': '❌',
                                'warning': '⚠️',
                                'info': 'ℹ️',
                            }.get(issue['severity'], '•')
                            print(f"   {severity_icon} 行 {issue['line']}: {issue['message']}")
                        if len(issues) > 5:
                            print(f"   ... 还有 {len(issues) - 5} 个问题")

                    suggestions = file_result.get('suggestions', [])
                    if suggestions:
                        print("   建议:")
                        for suggestion in suggestions:
                            print(f"   {suggestion}")
            print("=" * 60)


def main():
    """主函数"""
    # 打印欢迎信息
    print_banner()

    # 初始化 Agent
    agent = Agent()
    print(f"📂 工作目录: {agent.cwd}")
    print(f"🔧 已加载 {len(agent.get_available_skills())} 个技能模块\n")

    # 主循环
    while True:
        try:
            # 获取用户输入
            user_input = input(PROMPT).strip()

            # 跳过空输入
            if not user_input:
                continue

            # 处理用户输入
            response = agent.process(user_input)

            # 打印响应
            print_response(response)

            # 检查是否退出
            if response.get('action') == 'quit':
                break

        except KeyboardInterrupt:
            # 处理 Ctrl+C
            print("\n\n👋 程序被中断，再见！")
            break
        except EOFError:
            # 处理 Ctrl+D
            print("\n\n👋 输入结束，再见！")
            break
        except Exception as e:
            print(f"\n❌ 发生错误: {str(e)}")


if __name__ == '__main__':
    main()
