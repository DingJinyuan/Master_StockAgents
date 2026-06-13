"""
基于HelloAgents框架实现的多智能体金融分析系统 — 舆情分析Agent

基于 HelloAgents ReAct 范式，调用 mx-search 资讯搜索工具获取个股相关资讯、研报与公告，
结合大模型完成情感倾向判断与整体舆情研判，支持流式输出分析结果。

使用示例:
    from agents.sentiment_agent import create_sentiment_agent

    agent = create_sentiment_agent(llm=llm)
    result = agent.run("分析贵州茅台的舆情情况")
"""
from typing import Iterator, Optional

# 框架依赖
from hello_agents.agents.react_agent import ReActAgent
from hello_agents.core.llm import HelloAgentsLLM
from hello_agents.core.config import Config

# 项目内部依赖
from ..config import get_settings
from ..services.llm_service import get_llm
from ..tools.mx_search_tool import MXSearchTool
from hello_agents.tools import ToolRegistry
from ..prompts.sentiment_prompt import (
    SENTIMENT_SYSTEM_PROMPT
)


def create_sentiment_agent(
    llm: HelloAgentsLLM = None,
    system_prompt: str = None,
    max_steps: int = 3,
) -> ReActAgent:
    """
    创建舆情分析智能体实例
    Args:
        llm: 大模型实例，为空时自动加载全局默认模型
        system_prompt: 自定义系统提示词，为空则使用默认舆情提示词
        max_steps: 最大推理执行步数
    Returns:
        完成工具与参数配置的 ReActAgent 实例
    Raises:
        RuntimeError: 大模型初始化失败时抛出异常
    """
    # 加载全局默认大模型
    if llm is None:
        llm = get_llm()

    # 初始化工具注册表并注册资讯搜索工具
    registry = ToolRegistry()
    search_tool = MXSearchTool()
    registry.register_tool(search_tool)

    # 加载系统提示词
    prompt = system_prompt or SENTIMENT_SYSTEM_PROMPT

    # 实例化ReAct舆情分析智能体
    agent = ReActAgent(
        name="舆情分析Agent",
        llm=llm,
        tool_registry=registry,
        system_prompt=prompt,
        config=Config(temperature=0.3, max_tokens=4096),
        max_steps=max_steps,
    )
    return agent

def analyze_sentiment_stream(
    agent: ReActAgent,
    stock_code: str = "",
    stock_name: str = "",
) -> Iterator[dict]:
    """
    舆情分析流式对外接口
    发起资讯检索与舆情研判，统一转换为项目标准流式格式返回
    """
    stock_label = f"{stock_name}({stock_code})" if stock_name else stock_code

    yield {"type": "meta", "stock_code": stock_code, "stock_name": stock_name}
    yield {"type": "status", "content": f"正在搜索 {stock_label} 最新资讯..."}

    task = f"请搜索并分析股票 {stock_label} 的最新金融资讯、研报、公告，判断舆情趋势。"

    try:
        for event in agent.stream_run(task):
            if event.event_type == "status":
                yield {"type": "status", "content": event.content}

            elif event.event_type in ("text", "observation"):
                chunk = event.content or ""
                yield {"type": "delta", "content": chunk}

            elif event.event_type == "tool_call":
                yield {"type": "status", "content": "正在调用资讯搜索工具..."}

            elif event.event_type == "done":
                yield {"type": "done", "content": "舆情分析完成"}

            elif event.event_type == "error":
                yield {"type": "error", "content": event.content}

    except Exception as e:
        yield {"type": "error", "content": f"舆情分析失败: {str(e)}"}