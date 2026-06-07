"""
测试Agent系统初始化：加载所有智能体
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agents.agent_system import get_agent_system

def run_test():
    print("=" * 60)
    print("🧪 测试：Agent 系统初始化")
    print("=" * 60)

    try:
        system = get_agent_system()
        print("✅ 系统单例创建成功")

        system.get_advisor_agent()
        print("✅ 巴菲特Agent 加载成功")

        system.get_serenity_agent()
        print("✅ Serenity科技Agent 加载成功")

        system.get_fusion_role_agent()
        print("✅ 双角色对抗评审Agent 加载成功")

        print("\n🎉 初始化全部成功！")

    except Exception as e:
        print(f"\n❌ 错误：{e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_test()