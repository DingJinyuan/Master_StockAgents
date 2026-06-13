"""
双角色对抗评审融合Agent

采用 Reflection 多轮反思评审机制，实现价值派与科技派内容交叉互审、查漏补全、综合优化。
代码结构与调用规范完全对齐巴菲特评估Agent。
"""
from typing import Iterator, Optional

# 框架依赖
from hello_agents.agents.reflection_agent import ReflectionAgent
from hello_agents.core.llm import HelloAgentsLLM
from hello_agents.core.config import Config

# 项目内部依赖
from ..config import get_settings
from ..services.llm_service import get_llm
from ..prompts.fusion_role_prompt import (
    ROLE_FUSION_INIT_PROMPT,
    ROLE_FUSION_REFLECT_PROMPT,
    ROLE_FUSION_REFINE_PROMPT
)


def _get_fusion_role_reflect_count() -> int:
    """读取全局配置，获取融合评审最大反思迭代次数"""
    settings = get_settings()
    try:
        return max(0, int(settings.fusion_role_max_reflections))
    except:
        return 1


def create_fusion_role_agent(
    llm: HelloAgentsLLM = None,
    max_reflections: Optional[int] = None
) -> ReflectionAgent:
    """
    创建双角色对抗评审融合智能体
    加载三阶段提示词并配置反思迭代参数
    """
    if llm is None:
        llm = get_llm()

    if max_reflections is None:
        max_reflections = _get_fusion_role_reflect_count()

    prompt_dict = {
        "initial": ROLE_FUSION_INIT_PROMPT,
        "reflect": ROLE_FUSION_REFLECT_PROMPT,
        "refine": ROLE_FUSION_REFINE_PROMPT
    }

    agent = ReflectionAgent(
        name="双角色对抗评审融合Agent",
        llm=llm,
        system_prompt="你是复合型投研专家，分设价值派、科技派两个角色开展交叉对抗评审，客观挑错、补全逻辑。",
        config=Config(temperature=0.4, max_tokens=4096),
        max_iterations=max_reflections,
        custom_prompts=prompt_dict
    )
    return agent


# 接口结构与逻辑完全参照巴菲特评估Agent实现
def evaluate_fusion_stream(
    llm: HelloAgentsLLM,
    buffett_content: str,
    serenity_content: str,
    stock_code: str = "",
    stock_name: str = ""
) -> Iterator[dict]:
    """
    双角色对抗评审流式对外接口
    整合价值派、科技派两份分析内容，执行交叉评审并以标准流式格式返回结果
    """
    yield {"type": "meta", "stock_code": stock_code, "stock_name": stock_name}
    yield {"type": "status", "content": "3/3 价值派 & 科技派 交叉评审、优化综合报告..."}

    # 整合两份分析内容，组装为评审任务输入
    final_input = f"""
【巴菲特价值分析】
{buffett_content}

【Serenity科技分析】
{serenity_content}
"""

    agent = create_fusion_role_agent(llm=llm)

    try:
        for event in agent.stream_run(final_input, conversation_id=None):
            if event.event_type == "status":
                yield {"type": "status", "content": event.content}
            elif event.event_type == "text":
                chunk = event.content or ""
                yield {"type": "delta", "text": chunk, "content": chunk}
            elif event.event_type == "thought":
                yield {"type": "thought", "content": event.content}
            elif event.event_type == "done":
                yield {"type": "done", "content": "双角色对抗评审 · 综合分析完成"}
            elif event.event_type == "error":
                msg = event.content or ""
                yield {"type": "error", "message": msg, "content": msg}
    except Exception as e:
        msg = f"融合评审失败: {e}"
        yield {"type": "error", "message": msg, "content": msg}