"""
测试：双角色对抗评审（价值派 + 科技派 交叉互审）【分段带标题版】
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agents.agent_system import get_agent_system

def run_test():
    print("=" * 60)
    print("⚔️ 测试：双角色对抗评审（价值+科技）")
    print("=" * 60)

    system = get_agent_system()
    stock_code = "603290"
    stock_name = "斯达半导"

    # 分区块存储不同阶段内容
    part1 = ""  # 巴菲特价值分析
    part2 = ""  # 科技赛道分析
    part3 = ""  # 交叉评审核查
    part4 = ""  # 最终优化报告
    current_part = 1

    try:
        for msg in system.evaluate_fusion_stream(stock_code, stock_name):
            msg_type = msg["type"]
            content = msg.get("content", "")

            # 切换分段标记
            if msg_type == "split":
                if "维度切换" in content and current_part == 1:
                    current_part = 2
                elif "进入双角色对抗评审" in content and current_part == 2:
                    current_part = 3
                elif current_part == 3:
                    current_part = 4

            # 收集流式正文
            if msg_type == "delta":
                if current_part == 1:
                    part1 += content
                elif current_part == 2:
                    part2 += content
                elif current_part == 3:
                    part3 += content
                elif current_part == 4:
                    part4 += content

        # 统一格式化输出，带独立标题
        print("\n" + "="*60)
        print(f"📌 标的：{stock_name}({stock_code})")
        print("="*60)

        print("\n【一、巴菲特价值投资分析】")
        print("-" * 50)
        print(part1)

        print("\n【二、科技赛道供应链分析】")
        print("-" * 50)
        print(part2)

        print("\n【三、交叉评审核查意见】")
        print("-" * 50)
        print(part3)

        print("\n【四、综合优化最终报告】")
        print("-" * 50)
        print(part4)

        print("\n🎉 测试完成：双角色对抗评审正常运行！")

    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_test()