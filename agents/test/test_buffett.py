"""
测试：巴菲特价值分析
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agents.agent_system import get_agent_system

def run_test():
    print("=" * 60)
    print("📊 测试：巴菲特价值分析")
    print("=" * 60)

    system = get_agent_system()
    stock_code = "600036"
    stock_name = "招商银行"

    # 🔥 只收集最终完整文本，不逐字打印
    full_text = ""
    for msg in system.evaluate_buffett_stream(stock_code, stock_name):
        # 只收集 delta 内容
        if msg["type"] == "delta":
            full_text += msg.get("content", "")

    # ✅ 最后一次性输出完整报告
    print("\n" + "="*60)
    print(f"✅ 招商银行({stock_code}) 巴菲特价值分析报告")
    print("="*60 + "\n")
    print(full_text)

if __name__ == "__main__":
    run_test()