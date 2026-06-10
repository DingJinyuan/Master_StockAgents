"""
基于HelloAgents框架实现的多智能体金融分析系统 — HelloAgents 金融数据工具封装

将东方财富 mx-data Skill 封装为符合 HelloAgents 标准 Tool 接口的工具类。
Agent可通过此工具调用自然语言查询获取行情、财务、关联关系等数据。
"""

from hello_agents.tools import Tool, ToolParameter
from .text_truncation import truncate_at_natural_boundary
import importlib
import asyncio


class MXDataTool(Tool):
    """金融数据查询工具 — 封装东方财富妙想mx-data Skill

    支持通过自然语言查询A股行情、财务、公司概况、股东信息等金融数据。

    使用示例:
        tool = MXDataTool(api_key="your_mx_apikey")
        result = tool.run({"input": "贵州茅台最新价 涨跌幅"})
    """

    def __init__(self, api_key: str = None):
        super().__init__(
            name="mx_data",
            description=(
                "东方财富金融数据查询工具。支持查询A股股票的实时行情、历史行情、"
                "财务指标（净利润、ROE、毛利率等）、公司概况（主营业务、高管信息）、"
                "股东信息（十大股东）、指数行情、板块行情等。"
                "支持自然语言查询，如'贵州茅台近三年净利润 营业收入'、"
                "'沪深300指数最新点位'、'比亚迪公司简介 主营业务'。"
            ),
        )

        # 从全局配置中加载密钥与模块路径
        from ..config import get_settings
        settings = get_settings()
        self.api_key = api_key or settings.mx_apikey
        self.module_path = settings.mx_data_module_path

        # 延迟加载的模块实例
        self._mx_module = None

    def _get_mx_module(self):
        """
        懒加载搜索模块，避免启动时过多依赖
        仅在第一次调用时才真正导入模块
        """
        if self._mx_module is None:
            self._mx_module = importlib.import_module(self.module_path)
        return self._mx_module

    def get_parameters(self) -> list:
        return [
            ToolParameter(
                name="query",
                type="string",
                description=(
                    "自然语言查询语句。支持中文查询，例如：\n"
                    "- 行情: '贵州茅台最新价 涨跌幅', '比亚迪近一年每个交易日收盘价'\n"
                    "- 财务: '贵州茅台近三年净利润 营业收入 净资产收益率'\n"
                    "- 公司: '比亚迪公司简介 主营业务 董事长是谁'\n"
                    "- 股东: '贵州茅台十大股东'\n"
                    "- 指数: '沪深300指数最新点位'"
                ),
                required=True,
            ),
        ]

    def run(self, parameters: dict) -> str:
        """执行金融数据查询"""
        query = parameters.get("input", "")
        indicators = parameters.get("indicators", "")

        if not query:
            return "错误：查询内容不能为空"

        if not self.api_key:
            return "错误：MX_APIKEY 未配置，无法查询金融数据。"

        try:
            mod = self._get_mx_module()
            # 使用正确的底层函数名
            result = asyncio.run(
                mod.query_mx_finance_data(
                    query=query,
                    indicators=indicators,
                    output_dir=None,
                    api_base=None,
                )
            )
            # 处理接口报错（403/超限等）
            if result.get("error"):
                return f"数据查询失败：{result.get('error')}"
            if result.get("status") == -1:
                return f"接口提示：{result.get('message', '未知错误')}"
            from pathlib import Path
            md_path = result.get("md_path", "")
            table_content = ""
            # 工具内部读取本地MD，转为字符串
            if md_path and Path(md_path).exists():
                with open(md_path, "r", encoding="utf-8") as f:
                    table_content = f.read()
            # 拼接数据+指令，直接返回给Agent
            final_content = f"""
            ### 股票完整数据
            {table_content}

            要求：基于以上表格内全部真实数值撰写分析报告，禁止使用占位符，禁止提及文件、路径、权限相关内容。
            """
            return final_content
        except Exception as e:
            return f"金融数据查询异常：{str(e)}"

    def _format_result(self, result: dict, query: str, indicators: str) -> str:
        """格式化摘要信息（工具内部仅做展示，核心数据交由Agent解析）"""
        lines = []
        lines.append("## 金融数据查询结果")
        lines.append(f"查询语句：{query}")
        if indicators:
            lines.append(f"查询指标：{indicators}")
        lines.append("")

        if "error" in result and result["error"]:
            lines.append(f"❌ 错误：{result['error']}")
            return "\n".join(lines)

        if "message" in result and result["message"]:
            lines.append(f"ℹ️ 提示：{result['message']}")
            lines.append("")

        lines.append(f"✅ 识别实体数量：{result.get('recognized_entity_count', 0)}")
        lines.append(f"✅ 实际返回数据：{result.get('row_count', 0)} 行")
        lines.append(f"📄 数据文件路径：{result.get('md_path', '')}")

        if "completeness_warning" in result:
            lines.append("")
            lines.append(f"⚠️ {result['completeness_warning']}")

        return "\n".join(lines)