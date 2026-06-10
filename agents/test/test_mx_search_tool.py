import sys
from pathlib import Path


BASE = Path(__file__).parent.parent.parent  # 回到 StockAgents
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "HelloAgents Optimized"))  # 必须加这个
sys.path.insert(0, str(BASE / "skills"))

# 测试开始
print("=" * 60)
print("🧪 测试 MXSearchTool 金融资讯搜索工具")
print("=" * 60)

# 导入工具
from agents.tools.mx_search_tool import MXSearchTool

# 初始化
tool = MXSearchTool()

# 执行查询
params = {
    "input": "贵州茅台 最新研报 公告"
}

result = tool.run(params)

# 输出
print("\n✅ 运行结果：")
print(result)