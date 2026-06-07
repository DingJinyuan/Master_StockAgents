"""
测试：Serenity 科技供应链分析
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agents.agent_system import get_agent_system

def run_test():
    print("=" * 60)
    print("🚀 测试：Serenity 科技赛道分析")
    print("=" * 60)

    system = get_agent_system()
    stock_code = "603501"
    stock_name = "韦尔股份"

    for msg in system.evaluate_serenity_stream(stock_code, stock_name):
        t = msg["type"]
        content = msg.get("content") or msg.get("text", "")
        print(f"[{t}] {content}")

if __name__ == "__main__":
    run_test()