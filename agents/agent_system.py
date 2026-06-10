"""
基于HelloAgents框架实现的多智能体金融分析系统 — 智能体系统（统一Agent管理与流式调度）

基于 HelloAgents Optimized 框架，管理所有专业Agent的生命周期，
提供统一的流式分析接口供后端API调用。
"""

import sys
import os
import threading
from pathlib import Path
from typing import Optional

# ===================== 【只写一次】加载本地框架 =====================
_HELLO_AGENTS_PATH = Path(__file__).parent.parent / "HelloAgents Optimized"
if str(_HELLO_AGENTS_PATH) not in sys.path:
    sys.path.insert(0, str(_HELLO_AGENTS_PATH))

_SKILLS_PATH = Path(__file__).parent.parent / "skills"
if str(_SKILLS_PATH) not in sys.path:
    sys.path.insert(0, str(_SKILLS_PATH))

_BACKEND_PATH = Path(__file__).parent.parent / "backend"
if str(_BACKEND_PATH) not in sys.path:
    sys.path.insert(0, str(_BACKEND_PATH))
# ====================================================================

# 工具函数
def _coord_answer_cap_hint(max_chars: int) -> str:
    return (
        f"\n\n【硬性要求】最终答案全文不得超过约 {max_chars} 个汉字（含标点），"
        "分条简练，禁止复述工具返回的全文或大段粘贴。"
    )

def _apply_answer_cap(text: str, max_chars: Optional[int]) -> str:
    if max_chars is None or max_chars <= 0:
        return text or ""
    from .tools.text_truncation import truncate_at_natural_boundary
    t = (text or "").strip()
    if len(t) <= max_chars:
        return t
    return truncate_at_natural_boundary(t, max_chars, "\n\n…（已达字数上限）")

# 框架导入
from hello_agents.core.llm import HelloAgentsLLM
from hello_agents.core.config import Config
from agents.services.llm_service import get_llm
from .config import get_settings

# ===================== 系统主类 =====================
class StockAnalysisSystem:
    """股票多智能体分析系统 — 统一管理所有Agent"""

    def __init__(self):
        print("🔄开始初始化股票多智能体分析系统..")
        try:
            self._llm = get_llm()
            self.settings = get_settings()
            print("✅ LLM 大模型初始化完成")

            self._api_key = self.settings.mx_apikey
            if self._api_key:
                print("✅ 数据接口 API Key 加载完成")

            # 所有 Agent 懒加载
            self._advisor = None
            self._serenity_agent = None
            self._fusion_role_agent = None
            self._sentiment_agent = None
            self._data_analysis_agent = None  # 数据分析Agent实例
            self._duanyongping_agent = None
            self._initialized = True

            print("✅ 股票多智能体系统初始化成功！")

        except Exception as e:
            print(f"❌ 初始化失败: {str(e)}")
            import traceback
            traceback.print_exc()
            raise

    def _ensure_llm(self) -> HelloAgentsLLM:
        return self._llm

    # ------------------------------
    # 巴菲特 Agent
    # ------------------------------
    def get_advisor_agent(self):
        if self._advisor is None:
            from .sub_agents.advisor_agent import create_advisor_agent
            self._advisor = create_advisor_agent(llm=self._ensure_llm())
        return self._advisor

    def evaluate_buffett_stream(self, stock_code: str, stock_name: str = ""):
        from .sub_agents.advisor_agent import evaluate_buffett_stream
        yield from evaluate_buffett_stream(
            llm=self._ensure_llm(),
            stock_code=stock_code,
            stock_name=stock_name,
        )

    # ------------------------------
    # Serenity 科技 Agent
    # ------------------------------
    def get_serenity_agent(self):
        if self._serenity_agent is None:
            from .sub_agents.serenity_agent import create_serenity_agent
            self._serenity_agent = create_serenity_agent(llm=self._ensure_llm())
        return self._serenity_agent

    def evaluate_serenity_stream(self, stock_code: str, stock_name: str = ""):
        from .sub_agents.serenity_agent import evaluate_serenity_stream
        yield from evaluate_serenity_stream(
            llm=self._ensure_llm(),
            stock_code=stock_code,
            stock_name=stock_name,
        )

    # ------------------------------
    # 双角色融合评审
    # ------------------------------
    def get_fusion_role_agent(self):
        if self._fusion_role_agent is None:
            from .sub_agents.fusion_role_agent import create_fusion_role_agent
            self._fusion_role_agent = create_fusion_role_agent(llm=self._ensure_llm())
        return self._fusion_role_agent
    def evaluate_fusion_stream(self, stock_code: str, stock_name: str = ""):
        yield {"type": "meta", "stock_code": stock_code, "stock_name": stock_name}
        yield {"type": "status", "content": "1/3 正在生成巴菲特价值分析报告..."}

        # ====================== 巴菲特结果 ======================
        buffett_content = []
        for item in self.evaluate_buffett_stream(stock_code, stock_name):
            if item["type"] == "delta":
                buffett_content.append(item.get("text", ""))
            yield item
        buffett_content = "".join(buffett_content)

        # ====================== 【自动输出价值派标题】 ======================
        yield {"type": "delta", "content": "\n" + "=" * 60 + "\n"}
        yield {"type": "delta", "content": "📊【价值投资派 · 巴菲特分析】\n"}
        yield {"type": "delta", "content": "=" * 60 + "\n"}

        yield {"type": "split", "content": "\n\n---------- 维度切换 ----------\n\n"}
        yield {"type": "status", "content": "2/3 正在生成Serenity科技分析报告..."}

        # ====================== 科技结果 ======================
        serenity_content = []
        for item in self.evaluate_serenity_stream(stock_code, stock_name):
            if item["type"] == "delta":
                serenity_content.append(item.get("text", ""))
            yield item
        serenity_content = "".join(serenity_content)

        # ====================== 【自动输出科技派标题】 ======================
        yield {"type": "delta", "content": "\n" + "=" * 60 + "\n"}
        yield {"type": "delta", "content": "🚀【科技赛道派 · 产业分析】\n"}
        yield {"type": "delta", "content": "=" * 60 + "\n"}

        yield {"type": "split", "content": "\n\n---------- 进入双角色对抗评审 ----------\n\n"}

        # ====================== 【自动输出最终评审标题】 ======================
        yield {"type": "delta", "content": "=" * 60 + "\n"}
        yield {"type": "delta", "content": "⚖️【综合评审 · 最终优化报告】\n"}
        yield {"type": "delta", "content": "=" * 60 + "\n\n"}

        # 调用融合
        from .sub_agents.fusion_role_agent import evaluate_fusion_stream
        yield from evaluate_fusion_stream(
            llm=self._ensure_llm(),
            buffett_content=buffett_content,
            serenity_content=serenity_content,
            stock_code=stock_code,
            stock_name=stock_name
        )
    # ------------------------------
    # 舆情分析 Agent
    # ------------------------------
    def get_sentiment_agent(self):
        """获取舆情分析 Agent"""
        if self._sentiment_agent is None: # 没有才创建，用缓存
            from .sub_agents.sentiment_agent import create_sentiment_agent
            self._sentiment_agent = create_sentiment_agent(
                llm=self._ensure_llm(), # 传入大模型
            )
        return self._sentiment_agent # 返回单例
    def run_sentiment(
        self,
        stock_code: str,
        stock_name: str = "",
        *,
        max_answer_chars: Optional[int] = None,
    ) -> str:
        """非流式舆情分析 — 返回完整文本，供协调者Agent内部调用"""
        agent = self.get_sentiment_agent()
        stock_label = f"{stock_name}({stock_code})" if stock_name else stock_code
        task = f"请搜索并分析股票 {stock_label} 的最新金融资讯、研究报告和公告，判断市场舆情趋势。"
        if max_answer_chars:
            task += _coord_answer_cap_hint(max_answer_chars)
        try:
            out = (agent.run(task) or "").strip()
            if not out:
                return (
                    "[舆情分析未生成有效正文：可能因网络/超时或模型提前结束。"
                    "建议在个股页使用「AI舆情分析」流式重试，或在 .env 将 LLM_TIMEOUT 调至 300 后重启后端。]"
                )
            return _apply_answer_cap(out, max_answer_chars)
        except Exception as e:
            return f"[舆情分析失败: {e}]"
    def analyze_sentiment_stream(self, stock_code: str, stock_name: str = ""):
        """流式舆情分析"""
        from .sub_agents.sentiment_agent import analyze_sentiment_stream
        agent = self.get_sentiment_agent()
        yield from analyze_sentiment_stream(
            agent=agent,
            stock_code=stock_code,
            stock_name=stock_name,
        )
    # ------------------------------
    # 数据分析 Agent
    # ------------------------------
    def get_data_analysis_agent(self):
        """获取数据分析 Agent"""
        if self._data_analysis_agent is None:
            from  .sub_agents.data_analysis_agent import create_data_analysis_agent
            self._data_analysis_agent = create_data_analysis_agent(
                llm=self._ensure_llm(),  # 传入大模型
            )
        return self._data_analysis_agent
    def run_data_analysis(
        self,
        stock_code: str,
        stock_name: str = "",
        *,  #星号 * 后面的参数，调用时必须写名字，不能只写数字 / 值！
        max_answer_chars: Optional[int] = None,
        ) -> str:
        """非流式数据分析 — 返回完整文本，供协调者Agent内部调用"""
        agent=self.get_data_analysis_agent()
        stock_label = f"{stock_name}({stock_code})" if stock_name else stock_code
        task = f"""请查询股票 {stock_label} 的以下数据并进行综合分析：
        1. 实时行情（价格、涨跌幅、成交量、换手率等）
        2. 核心财务指标（ROE、净利润、营收增长率、毛利率等）
        3. 估值水平（市盈率、市净率、股息率等）
        4. 公司基本概况

        请给出专业的数据分析报告。"""
        if max_answer_chars:
            task += _coord_answer_cap_hint(max_answer_chars)
        try:
            out = (agent.run(task) or "").strip()
            if not out:
                return (
                    "[数据分析未生成有效正文：可能因网络/超时或模型提前结束。"
                    "建议使用个股页「AI数据分析」流式重试，或在 .env 将 LLM_TIMEOUT 调至 300 后重启后端。]"
                )
            return _apply_answer_cap(out, max_answer_chars)
        except Exception as e:
            return f"[数据分析失败: {e}]"

    def analyze_data_stream(self, stock_code: str, stock_name: str = ""):
        """流式数据分析"""
        from .sub_agents.data_analysis_agent import analyze_data_stream
        yield from analyze_data_stream(
            agent=self.get_data_analysis_agent(),
            stock_code=stock_code,
            stock_name=stock_name,
        )
    # ------------------------------
    # 段永平 Agent
    # ------------------------------
    def get_duanyongping_agent(self):
        """duanyongping agent"""
        if self._duanyongping_agent is None:
            from .sub_agents.duanyongping_agent import create_duanyongping_agent
            self._duanyongping_agent = create_duanyongping_agent(llm=self._ensure_llm())
        return self._duanyongping_agent
    def run_duanyongping(
        self,
        task: str,
        *,
        max_answer_chars: Optional[int] = None,
    ) -> str:
        """非流式投资建议 — 返回完整文本，供协调者Agent内部调用"""
        agent = self.get_duanyongping_agent()
        if max_answer_chars:
            task = task + _coord_answer_cap_hint(max_answer_chars)
        try:
            out = (agent.run(task) or "").strip()
            return _apply_answer_cap(out, max_answer_chars)
        except Exception as e:
            return f"[投资分析失败: {e}]"
    # ---- AI 对话助手（协调者）----

    def chat_stream(self, user_message: str, history: list = None):
        """AI对话助手流式接口 - 协调者Agent解析用户需求并调度子Agent"""
        from .sub_agents.coordinator_agent import coordinator_chat_stream
        yield from coordinator_chat_stream(
            llm=self._ensure_llm(),
            user_message=user_message,
            history=history or [],
            agent_system=self,
        )
    # ---- 健康检查 ----
    def is_ready(self) -> bool:
        try:
            self._ensure_llm()
            return True
        except Exception:
            return False
# ===================== 单例模式 =====================
_agent_lock = threading.Lock()
_agent_system_instance: Optional["StockAnalysisSystem"] = None

def get_agent_system() -> "StockAnalysisSystem":
    global _agent_system_instance
    if _agent_system_instance is None:
        with _agent_lock:
            if _agent_system_instance is None:
                _agent_system_instance = StockAnalysisSystem()
    return _agent_system_instance