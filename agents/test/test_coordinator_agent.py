"""
多角色协调器测试
测试：段永平 / 巴菲特 / Serenity 三大智能体调度
"""
import sys
from pathlib import Path

# 补全项目路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# 导入系统主类
from agents.agent_system import get_agent_system


def run_role_test():
    print("=" * 65)
    print("🚀 多角色协调器测试：段永平 / 巴菲特 / Serenity")
    print("=" * 65)

    # 初始化智能体系统
    agent_system = get_agent_system()

    # 测试用例（分别触发不同角色、混合角色）
    test_cases = [
        "分析一下贵州茅台 商业模式与长期价值",
        "贵州茅台 护城河与安全边际怎么样",
        "分析贵州茅台 行业赛道与科技前景",
        "综合评价贵州茅台 投资价值",
        "万通发展 适合长期持有吗"
    ]

    for idx, question in enumerate(test_cases, 1):
        print(f"\n【第 {idx} 轮提问】{question}")
        print("-" * 60)

        history = []
        # 只传 消息 + 历史，不再额外传 llm
        for msg in agent_system.chat_stream(question, history):
            msg_type = msg.get("type", "")
            content = msg.get("content", "")
            print(f"[{msg_type}] {content}")

        print("-" * 60 + "\n")

    print("✅ 所有测试执行完毕")


if __name__ == "__main__":
    run_role_test()