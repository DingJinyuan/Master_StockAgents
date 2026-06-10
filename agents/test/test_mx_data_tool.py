import sys
from pathlib import Path

# 自动配置正确路径（适配你的项目）
BASE_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "HelloAgents Optimized"))
sys.path.insert(0, str(BASE_DIR / "skills"))

# 测试标题
print("=" * 60)
print("🧪 测试 MXDataTool 金融数据查询工具")
print("=" * 60)

# 导入工具
from agents.tools.mx_data_tool import MXDataTool

# 初始化工具
tool = MXDataTool()

# ======================
# 测试 1：单股票查询
# ======================
print("\n📌 测试 1：单股票查询（贵州茅台）")
params1 = {
    "input": "贵州茅台(600519) 最新价格、涨跌幅、市盈率、总市值",
    "indicators": "最新价格、涨跌幅、市盈率、总市值"
}
result1 = tool.run(params1)
print(result1)

print("\n" + "-"*80 + "\n")

# ======================
# 测试 2：多股票批量查询
# ======================
print("📌 测试 2：多股票批量查询")
params2 = {
    "input": "贵州茅台、五粮液、宁德时代 近一年营业收入、净利润",
    "indicators": "近一年营业收入、净利润"
}
result2 = tool.run(params2)
print(result2)