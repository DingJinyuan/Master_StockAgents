"""
基于HelloAgents框架实现的多智能体金融分析系统 — HelloAgents 资讯搜索工具封装

将东方财富妙想资讯搜索能力封装为标准工具类，
支持通过自然语言查询检索时效性金融信息，数据来源于妙想大模型。

适用场景：
- 最新新闻与政策动态
- 公司公告与重要事件跟踪
- 券商研报与市场解读
- 宏观事件对市场板块影响分析
"""

from hello_agents.tools import Tool, ToolParameter
from .text_truncation import truncate_at_natural_boundary
import importlib
import asyncio
import json
from pathlib import Path  # 这里补上！

# 单条资讯正文最大展示长度
MX_SEARCH_CONTENT_MAX_CHARS = 2500


class MXSearchTool(Tool):
    """
    金融资讯搜索工具
    提供基于自然语言的金融信息检索能力，可查询个股、板块、政策、市场动态等信息。
    支持返回结构化的资讯内容，包括新闻、研报、公告、机构解读等公开信息。
    """

    def __init__(self, api_key: str = None):
        super().__init__(
            name="mx_search",
            description=(
                "通过自然语言查询金融资讯，支持个股新闻、公司公告、券商研报、"
                "政策解读、市场动态、宏观影响分析等场景，数据来源为妙想大模型。"
            ),
        )

        from ..config import get_settings
        settings = get_settings()
        self.api_key = api_key or settings.mx_apikey
        self.module_path = settings.mx_search_module_path
        self._mx_module = None

    def _get_mx_module(self):
        if self._mx_module is None:
            self._mx_module = importlib.import_module(self.module_path)
        return self._mx_module

    def get_parameters(self) -> list:
        return [
            ToolParameter(
                name="query",
                type="string",
                description=(
                    "自然语言查询文本，建议包含明确的查询目标：\n"
                    "• 个股资讯：贵州茅台最新研报\n"
                    "• 板块动态：新能源板块近期政策解读\n"
                    "• 宏观影响：美联储加息对A股影响\n"
                    "• 市场解读：今日大盘异动原因分析"
                ),
                required=True,
            ),
        ]

    def run(self, parameters):
        query = parameters.get("input", "")
        if not query:
            return "错误：查询内容不能为空"

        if not self.api_key:
            return "错误：MX_APIKEY 未配置，无法搜索资讯。"

        try:
            mod = self._get_mx_module()
            result = asyncio.run(
                mod.query_financial_news(
                    query=query,
                    output_dir=None,
                    save_to_file=True
                )
            )

            # 读取 TXT 文件
            txt_path = result.get("txt_path", "")
            file_content = ""
            if txt_path and Path(txt_path).exists():
                with open(txt_path, "r", encoding="utf-8") as f:
                    file_content = f.read()

            # 兜底解析 JSON
            if not file_content:
                file_content = self._format_result(result, query)

            # 返回给模型
            final_text = f"""
## 资讯原始内容
{file_content}

分析要求：
1. 严格基于上方真实资讯、公告、研报内容开展舆情分析，禁止编造信息；
2. 按照指定格式输出：舆情总览、核心事件、情感趋势、风险提示、综合研判；
3. 文末必须标注：以上分析仅供参考，不构成投资建议。
"""
            return final_text

        except Exception as e:
            return f"资讯搜索异常：{str(e)}"

    def _format_result(self, result: dict, query: str) -> str:
        lines = []
        raw_data = []
        try:
            content_str = result.get("content", "{}")
            content_dict = json.loads(content_str)
            raw_data = content_dict.get("data", [])
            if not raw_data:
                raw_data = result.get("raw", {}).get("llmSearchResponse", {}).get("data", [])
        except Exception:
            raw_data = []

        if not isinstance(raw_data, list):
            raw_data = []

        if not raw_data:
            return f"## 资讯搜索结果\n查询: {query}\n未找到相关金融资讯"

        type_map = {
            "REPORT": "研报",
            "NOTICE": "公告",
            "INV_NEWS": "新闻",
            "NEWS": "新闻"
        }

        lines.append(f"## 资讯搜索结果")
        lines.append(f"查询关键词: {query}")
        lines.append(f"✅ 共找到 {len(raw_data)} 条有效信息\n")

        show_items = raw_data[:15]
        for idx, item in enumerate(show_items):
            if not isinstance(item, dict):
                continue

            title = item.get("title", "无标题")
            content = item.get("content", "").strip()
            date = item.get("date", "")[:10]
            info_type = item.get("informationType", "")
            url = item.get("jumpUrl", "")

            type_cn = type_map.get(info_type, "资讯")
            lines.append(f"### {idx + 1}.【{type_cn}】{title}")
            if date:
                lines.append(f"📅 日期: {date}")
            if url:
                lines.append(f"🔗 链接: {url}")
            lines.append("")

            if len(content) > 600:
                content = content[:600] + "……"
            lines.append(content)
            lines.append("-" * 50)
            lines.append("")

        if len(raw_data) > 15:
            lines.append(f"\n⚠️ 仅展示前15条，总共有 {len(raw_data)} 条数据")

        return "\n".join(lines)