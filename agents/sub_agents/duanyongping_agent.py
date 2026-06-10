"""
基于HelloAgents框架实现的多智能体金融分析系统 — 段永平Agent

基于 HelloAgents ReActAgent，根据提供的数据进行综合分析并给出投资建议。
允许协调者Agent调用，支持流式输出。
"""

from typing import Iterator, Optional

# HelloAgents 框架依赖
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
    """创建段永平投资顾问Agent

        Args:
            llm: HelloAgentsLLM实例
            system_prompt: 自定义系统提示词
            max_steps: 最大推理步数

        Returns:
            配置好的ReActAgent实例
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
    """流式投资建议 - 供协调者Agent调用

    Args:
        agent: 已配置的投资顾问Agent
        task: 分析任务和数据

    Yields:
        dict: {"type": "status"|"delta"|"done"|"error", "content": str}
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

