"""
Serenity 硬核科技供应链分析 Agent
适配：AI算力、半导体、光子、先进封装、核心材料/设备等硬核科技标的
基于多轮反思评审机制，对标科技版巴菲特投资体系
"""
from typing import Iterator, Optional

# HelloAgents 框架依赖
from hello_agents.agents.reflection_agent import ReflectionAgent
from hello_agents.core.llm import HelloAgentsLLM
from hello_agents.core.config import Config
from hello_agents.core.stream import StreamEvent

# 项目内部相对导入
from ..config import get_settings
from ..services.llm_service import get_llm
from ..tools.text_truncation import truncate_at_natural_boundary
from ..prompts.serenity_prompt import (
    SERENITY_INITIAL_PROMPT,
    SERENITY_REFLECT_PROMPT,
    SERENITY_REFINE_PROMPT
)


def _max_reflections_from_config() -> int:
    """从全局配置读取最大反思评审轮数"""
    settings = get_settings()
    try:
        return max(0, int(settings.serenity_max_reflections))
    except (ValueError, TypeError):
        return 0


def create_serenity_agent(
    llm: HelloAgentsLLM = None,
    custom_prompts: dict = None,
    max_reflections: Optional[int] = None,
) -> ReflectionAgent:
    """
    创建 Serenity 硬核科技供应链分析 Agent
    :param llm: 外部传入LLM实例，为空则使用全局单例
    :param custom_prompts: 自定义提示词
    :param max_reflections: 最大反思迭代轮数
    :return: 初始化完成的 ReflectionAgent
    """
    # 优先使用全局懒加载 LLM 单例
    if llm is None:
        llm = get_llm()

    # 读取默认反思轮数
    if max_reflections is None:
        max_reflections = _max_reflections_from_config()

    # 绑定三段式提示词
    prompts = custom_prompts or {
        "initial": SERENITY_INITIAL_PROMPT,
        "reflect": SERENITY_REFLECT_PROMPT,
        "refine": SERENITY_REFINE_PROMPT,
    }

    agent = ReflectionAgent(
        name="Serenity-科技供应链分析Agent",
        llm=llm,
        system_prompt="你是专注AI、半导体、光电子、先进制造领域的供应链分析师，恪守Serenity投资框架，重视技术壁垒、供应链瓶颈与客观风险。",
        config=Config(temperature=0.4, max_tokens=4096),
        max_iterations=max_reflections,
        custom_prompts=prompts,
    )
    return agent


def evaluate_serenity_stream(
    llm: HelloAgentsLLM = None,
    stock_code: str = "",
    stock_name: str = "",
) -> Iterator[dict]:
    """
    流式接口：Serenity 科技标的分析（对外统一调用入口）
    输出标准流式事件：meta / status / delta / thought / done / error
    """
    if llm is None:
        llm = get_llm()

    # 推送基础元数据
    yield {"type": "meta", "stock_code": stock_code, "stock_name": stock_name}
    yield {"type": "status", "content": "正在加载产业链、财务、公司基本面数据..."}

    # 采集股票全量数据
    try:
        data_context = _collect_stock_data(stock_code, stock_name)
    except Exception as e:
        msg = f"数据采集失败：{str(e)}"
        yield {"type": "error", "message": msg, "content": msg}
        return

    yield {"type": "status", "content": "数据加载完成，开始供应链与技术壁垒分析及多轮评审..."}

    # 组装任务文本
    task_content = f"""
## 标的原始数据
{data_context}
请按照Serenity硬核科技投资框架完成全面分析。
"""

    # 初始化Agent并替换动态变量
    agent = create_serenity_agent(llm=llm)
    agent.prompts["initial"] = SERENITY_INITIAL_PROMPT.replace(
        "{stock_code}", stock_code
    ).replace("{stock_name}", stock_name).replace("{data_context}", data_context)

    # 流式运行并转发事件
    try:
        for event in agent.stream_run(task_content, conversation_id=None):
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
                err_msg = event.content or ""
                yield {"type": "error", "message": err_msg, "content": err_msg}
    except Exception as e:
        err_msg = f"分析流程异常：{str(e)}"
        yield {"type": "error", "message": err_msg, "content": err_msg}


def _collect_stock_data(stock_code: str, stock_name: str = "") -> str:
    """
    采集行情、财务、公司概况、舆情数据
    完全复用现有数据服务，科技标的重点依赖财务+公司业务描述
    """
    parts = []
    try:
        from app.services import market_service, news_service

        # 行情数据
        try:
            quote = market_service.get_stock_quote(stock_code)
            if quote and quote.get("success"):
                parts.append(f"## 行情数据\n```json\n{_truncate(str(quote), 3000)}\n```")
        except Exception:
            parts.append("## 行情数据\n获取失败")

        # 财务数据（科技股重点看营收、增速、研发费用、现金流）
        try:
            financial = market_service.get_stock_financial(stock_code)
            if financial and financial.get("success"):
                parts.append(f"## 财务数据\n```json\n{_truncate(str(financial), 4000)}\n```")
        except Exception:
            parts.append("## 财务数据\n获取失败")

        # 公司概况（重点：主营业务、技术、产品、客户）
        try:
            profile = market_service.get_stock_profile(stock_code)
            if profile and profile.get("success"):
                parts.append(f"## 公司概况\n```json\n{_truncate(str(profile), 3000)}\n```")
        except Exception:
            parts.append("## 公司概况\n获取失败")

        # 行业舆情、产业动态
        try:
            sentiment = news_service.analyze_sentiment(stock_code)
            if sentiment and sentiment.get("success"):
                parts.append(f"## 行业舆情与动态\n```json\n{_truncate(str(sentiment), 3000)}\n```")
        except Exception:
            parts.append("## 行业舆情与动态\n获取失败")

    except Exception as e:
        parts.append(f"## 数据收集异常\n{str(e)}")

    return "\n\n".join(parts) if parts else "暂无有效分析数据"


def _truncate(text: str, max_len: int) -> str:
    """内部快捷调用全局智能文本截断工具"""
    return truncate_at_natural_boundary(text or "", max_len, "...[内容过长已截断]")