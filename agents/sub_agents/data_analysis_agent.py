"""
基于HelloAgents框架实现的多智能体金融分析系统 — 数据分析Agent

基于 HelloAgents ReAct 智能体范式，调用 mx_data 数据工具获取个股行情、财务、估值等信息，
完成个股基本面与技术面综合分析，并以流式方式输出结果。
"""
from typing import Iterator, Optional
import json
from pathlib import Path

# 框架依赖
from hello_agents.agents.react_agent import ReActAgent
from hello_agents.core.llm import HelloAgentsLLM
from hello_agents.core.config import Config

# 项目内部依赖
from ..config import get_settings
from ..services.llm_service import get_llm

from agents.tools.mx_data_tool import MXDataTool
from hello_agents.tools import ToolRegistry
from ..prompts.data_analysis_prompt import (
    DATA_ANALYSIS_PROMPT
)

def create_data_analysis_agent(
    llm: HelloAgentsLLM = None,
    system_prompt: str = None,
    max_steps: int = 10,
) -> ReActAgent:
    """
    创建数据分析智能体实例
    注册数据查询工具，加载对应分析提示词并配置运行参数
    """
    if llm is None:
        llm = get_llm()

    registry = ToolRegistry()
    data_tool = MXDataTool()
    registry.register_tool(data_tool)

    prompt = system_prompt or DATA_ANALYSIS_PROMPT

    agent = ReActAgent(
        name="数据分析Agent",
        llm=llm,
        tool_registry=registry,
        system_prompt=prompt,
        config=Config(temperature=0.2, max_tokens=4096),
        max_steps=max_steps,
    )
    return agent


def analyze_data_stream(
    agent: ReActAgent,
    stock_code: str = "",
    stock_name: str = "",
) -> Iterator[dict]:
    """
    数据分析流式对外接口
    下发基础信息、执行数据查询与分析，统一转换为项目标准流式格式返回
    """
    stock_label = f"{stock_name}({stock_code})" if stock_name else stock_code

    yield {"type": "meta", "stock_code": stock_code, "stock_name": stock_name}
    yield {"type": "status", "content": f"正在查询 {stock_label} 的行情和财务数据..."}

    task = f"""
    请调用 mx_data 工具查询 {stock_label} 全部数据：实时行情、核心财务指标、估值水平、公司基本概况。
    收到数据后直接撰写完整分析报告，禁止二次调用工具、禁止写大纲与铺垫。
    """

    tool_call_count = 0
    try:
        for event in agent.stream_run(task):
            if event.event_type == "tool_call":
                tool_call_count += 1
                if tool_call_count > 1:
                    yield {"type": "status", "content": "⚠️ 工具已调用1次，数据查询结束，禁止再次调用。"}
                    continue
                yield {"type": "status", "content": "正在调用数据查询工具..."}
            elif event.event_type == "status":
                yield {"type": "status", "content": event.content}
            elif event.event_type == "text":
                yield {"type": "delta", "content": event.content}
            elif event.event_type == "tool_call":
                yield {"type": "status", "content": f"正在查询: {event.metadata.get('tool_name', '')}"}
            elif event.event_type == "done":
                yield {"type": "done"}
            elif event.event_type == "error":
                yield {"type": "error", "content": event.content}
    except Exception as e:
        yield {"type": "error", "content": f"数据分析出错: {e}"}