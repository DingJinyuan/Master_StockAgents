"""
基于HelloAgents框架实现的多智能体金融分析系统 — 巴菲特评估Agent（投资顾问Agent）

基于 HelloAgents ReflectionAgent 反思范式，结合巴菲特价值投资理念，
完成个股深度价值评估。**仅限独立巴菲特评估界面调用，不对外提供给协调器调度**。
整体支持流式输出评估报告。
"""
from typing import Iterator, Optional

# 框架依赖
from hello_agents.agents.reflection_agent import ReflectionAgent
from hello_agents.core.llm import HelloAgentsLLM
from hello_agents.core.config import Config
from hello_agents.core.stream import StreamEvent

# 项目内部依赖（相对导入，适配包结构）
from ..config import get_settings
from ..services.llm_service import get_llm
from ..tools.text_truncation import truncate_at_natural_boundary
from ..prompts.advisor_prompt import (
    BUFFETT_INITIAL_PROMPT,
    BUFFETT_REFLECT_PROMPT,
    BUFFETT_REFINE_PROMPT
)


def _max_reflections_from_config() -> int:
    """读取全局配置，获取Agent最大反思迭代次数"""
    settings = get_settings()
    try:
        return max(0, int(settings.buffett_max_reflections))
    except (ValueError, TypeError):
        return 0


def create_advisor_agent(
    llm: HelloAgentsLLM = None,
    custom_prompts: dict = None,
    max_reflections: Optional[int] = None,
) -> ReflectionAgent:
    """
    创建巴菲特价值评估智能体
    执行流程：初始分析内容生成 → 反思校验问题 → 迭代优化改写
    Args:
        llm: 大模型实例
        custom_prompts: 自定义三阶段提示词集合
        max_reflections: 最大反思迭代次数；传None则自动读取全局配置
    """
    # 优先使用全局单例大模型
    if llm is None:
        llm = get_llm()

    if max_reflections is None:
        max_reflections = _max_reflections_from_config()

    prompts = custom_prompts or {
        "initial": BUFFETT_INITIAL_PROMPT,
        "reflect": BUFFETT_REFLECT_PROMPT,
        "refine": BUFFETT_REFINE_PROMPT,
    }

    agent = ReflectionAgent(
        name="巴菲特评估Agent",
        llm=llm,
        system_prompt="你是一位精通巴菲特价值投资理念的资深投资顾问，擅长护城河分析和安全边际评估。",
        config=Config(temperature=0.4, max_tokens=4096),
        max_iterations=max_reflections,
        custom_prompts=prompts,
    )

    return agent


def evaluate_buffett_stream(
    llm: HelloAgentsLLM = None,
    stock_code: str = "",
    stock_name: str = "",
) -> Iterator[dict]:
    """
    巴菲特评估流式对外入口（前端专用调用接口）
    流程：采集个股全量数据 → 调用反思型Agent → 流式返回评估报告
    """
    if llm is None:
        llm = get_llm()
    # 下发股票基础元数据
    yield {"type": "meta", "stock_code": stock_code, "stock_name": stock_name}
    yield {"type": "status", "content": "正在获取分析数据..."}
    # 采集个股行情、财务、舆情等数据
    try:
        data_context = _collect_stock_data(stock_code, stock_name)
    except Exception as e:
        msg = f"数据获取失败: {e}"
        yield {"type": "error", "message": msg, "content": msg}
        return

    yield {"type": "status", "content": f"数据获取完成，开始巴菲特式评估分析..."}
    # 拼接分析任务文本
    task = f"""
## 分析数据:
{data_context}

请对股票 {stock_name}({stock_code}) 进行巴菲特式价值投资分析。
"""

    agent = create_advisor_agent(llm=llm)
    # 动态替换提示词中的股票与数据占位符
    agent.prompts["initial"] = BUFFETT_INITIAL_PROMPT.replace(
        "{stock_code}", stock_code
    ).replace("{stock_name}", stock_name).replace("{data_context}", data_context)

    try:
        # 遍历框架原生流式事件，转为项目统一流格式
        for event in agent.stream_run(task, conversation_id=None):
            if event.event_type == "status":
                yield {"type": "status", "content": event.content}
            elif event.event_type == "text":
                chunk = event.content or ""
                yield {"type": "delta", "text": chunk, "content": chunk}
            elif event.event_type == "thought":
                yield {"type": "thought", "content": event.content}
            elif event.event_type == "done":
                yield {"type": "done"}
            elif event.event_type == "error":
                msg = event.content or ""
                yield {"type": "error", "message": msg, "content": msg}
    except Exception as e:
        msg = f"分析过程出错: {e}"
        yield {"type": "error", "message": msg, "content": msg}


def _collect_stock_data(stock_code: str, stock_name: str = "") -> str:
    """整合个股多维度数据：行情、财务、公司概况、舆情资讯"""
    parts = []
    try:
        from app.services import market_service, news_service

        # 读取实时行情数据
        try:
            quote = market_service.get_stock_quote(stock_code)
            if quote and quote.get("success"):
                parts.append(f"## 行情数据\n```json\n{_truncate(str(quote), 3000)}\n```")
        except Exception:
            parts.append("## 行情数据\n获取失败")

        # 读取财务指标数据
        try:
            financial = market_service.get_stock_financial(stock_code)
            if financial and financial.get("success"):
                parts.append(f"## 财务数据\n```json\n{_truncate(str(financial), 4000)}\n```")
        except Exception:
            parts.append("## 财务数据\n获取失败")

        # 读取公司基础信息
        try:
            profile = market_service.get_stock_profile(stock_code)
            if profile and profile.get("success"):
                parts.append(f"## 公司概况\n```json\n{_truncate(str(profile), 3000)}\n```")
        except Exception:
            parts.append("## 公司概况\n获取失败")

        # 读取舆情分析数据
        try:
            sentiment = news_service.analyze_sentiment(stock_code)
            if sentiment and sentiment.get("success"):
                parts.append(f"## 舆情数据\n```json\n{_truncate(str(sentiment), 3000)}\n```")
        except Exception:
            parts.append("## 舆情数据\n获取失败")

    except Exception as e:
        parts.append(f"## 数据收集错误\n{str(e)}")

    return "\n\n".join(parts) if parts else "暂无可用数据"


def _truncate(text: str, max_len: int) -> str:
    """内部工具：按长度截断文本，避免内容过长"""
    return truncate_at_natural_boundary(text or "", max_len, "...[已截断]")