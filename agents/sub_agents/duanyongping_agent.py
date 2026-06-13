"""
基于HelloAgents框架实现的多智能体金融分析系统 — 段永平投资分析Agent

基于 HelloAgents ReAct 范式，结合段永平投资理念完成个股综合研判并输出投资建议。
支持被协调者Agent调度，同时提供标准流式输出能力。
"""

from typing import Iterator, Optional

# HelloAgents 框架核心依赖
from hello_agents.agents.react_agent import ReActAgent
from hello_agents.tools import ToolRegistry
from hello_agents.core.llm import HelloAgentsLLM
from hello_agents.core.config import Config
from hello_agents.core.stream import StreamEvent
# 项目内部相对导入
from ..config import get_settings
from ..services.llm_service import get_llm
from ..tools.text_truncation import truncate_at_natural_boundary
from ..prompts.duanyongping_prompt import (
    DUAN_YONGPING_PROMPT
)

def create_duanyongping_agent(
    llm: HelloAgentsLLM = None,
    system_prompt: str = None,
    max_steps: int = 5,
)-> ReActAgent:
    """
    创建段永平投资分析智能体实例
    Args:
        llm: 大模型实例
        system_prompt: 自定义系统提示词
        max_steps: 最大推理步数
    Returns:
        已完成配置的 ReActAgent 实例
    """

    if llm is None:
        llm = get_llm()

    registry = ToolRegistry()

    prompt = system_prompt or DUAN_YONGPING_PROMPT

    agent=ReActAgent(
        name="投资顾问段永平Agent",
        llm=llm,
        tool_registry=registry,
        system_prompt=prompt,
        config=Config(temperature=0.35, max_tokens=4096),
        max_steps=max_steps,
    )
    return agent

def advise_stream(
    agent: ReActAgent,
    task: str,
) -> Iterator[dict]:
    """
    段永平分析流式接口（专供协调者Agent调用）
    Args:
        agent: 已初始化的智能体实例
        task: 分析任务文本与个股数据
    Yields:
        项目统一流式字典，包含状态、内容、结束、错误类型
    """
    if agent is None:
        yield {"type": "error", "content": "投资顾问段永平Agent未初始化"}
        return

    yield {"type": "status", "content": "投资顾问段永平正在分析..."}

    try:
        result = agent.run(task)
        yield {"type": "delta", "content": result}
        yield {"type": "done"}
    except Exception as e:
        yield {"type": "error", "content": f"投资分析出错: {e}"}