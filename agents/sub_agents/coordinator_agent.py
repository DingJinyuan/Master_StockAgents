"""
基于HelloAgents框架实现的多智能体金融分析系统 — AI对话协调者Agent

自动解析用户提问，智能路由并调度对应子Agent：段永平 / 巴菲特 / Serenity。
所有子Agent采用非流式执行，协调者收集完整结果后，统一整合并以流式形式返回给前端。
"""

from typing import Iterator, Optional
import re
# HelloAgents 框架核心依赖
from hello_agents.core.llm import HelloAgentsLLM
import sys
from io import StringIO
from contextlib import redirect_stdout
# 项目内部相对导入
from ..tools.text_truncation import truncate_at_natural_boundary
from ..config import get_settings
from ..services.llm_service import get_llm

# 各子角色单独输出字符上限
COORD_DUAN_MAX_CHARS = 2200
COORD_BUFFETT_MAX_CHARS = 2200
COORD_SERENITY_MAX_CHARS = 2200
# 单角色内容分段截断上限
COORD_MERGE_SECTION_MAX_CHARS = 3000
# 合并后整体输出建议字符上限
COORD_MERGE_OUTPUT_CHARS_HINT = 3000
# 多角色内容整合流式输出Token上限
COORD_MERGE_MAX_TOKENS = 1200

# 加载路由决策提示词
from ..prompts.coordinator_prompt import (
    AGENT_SELECTION_PROMPT
)

def coordinator_chat_stream(
    llm: HelloAgentsLLM,
    user_message: str,
    history: list,
    agent_system,
) -> Iterator[dict]:
    """
    对话协调者统一流式入口
    自动调度：段永平、巴菲特、Serenity 三大分析角色
    """
    yield {"type": "thinking", "content": "正在分析您的问题...\n"}
    # 从用户问题与对话历史中提取股票代码、股票名称
    stock_info = _extract_stock_info(user_message, history)

    # 第一步：执行角色路由决策
    yield {"type": "status", "content": "路由决策：正在判断是否调用分析引擎...\n"}
    agents_to_call = _select_agents(llm, user_message)
    yield {"type": "status", "content": f"路由结果: {_agents_label(agents_to_call)}\n"}

    # 未匹配到分析角色，进入通用问答逻辑
    if not agents_to_call:
        yield from _handle_general(llm, user_message, history, agent_system, stock_info)
        yield {"type": "done"}
        return

    code = stock_info.get("code", "")
    name = stock_info.get("name", "")
    # 未识别到有效股票信息，引导用户补充
    if not code and not name :
        yield {"type": "thinking", "content": "请提供具体的股票代码或名称，我可以为您做更精准的分析。"}
        yield {"type": "done"}
        return

    # 第二步：串行调用指定分析角色，收集完整结果
    agent_results = {}
    yield {"type": "status", "content": "正在依次调用分析引擎...\n"}

    # 调用 段永平 分析角色
    if "duanyongping" in agents_to_call:
        yield {"type": "thinking", "content": "> 正在生成【段永平】视角分析...\n"}
        task_text = f"针对股票 {name}({code})，结合你的投资理念回答问题：{user_message}"
        with redirect_stdout(StringIO()):
            final_report = agent_system.run_duanyongping(
                task=task_text,
                max_answer_chars=COORD_DUAN_MAX_CHARS
            )
        # 控制台调试输出
        print("\n" + "=" * 50)
        print(f"【DEBUG-duanyongping 原始返回】\n{final_report}")
        print("=" * 50 + "\n")
        agent_results["duanyongping"] = final_report
        yield {"type": "status", "content": "段永平视角分析完成\n"}

    # 调用 巴菲特 分析角色
    if "buffett" in agents_to_call:
        yield {"type": "thinking", "content": "> 正在生成【巴菲特】价值投资分析...\n"}
        buffett_content = []
        for item in agent_system.evaluate_buffett_stream(code, name):
            if item["type"] == "delta":
                buffett_content.append(item.get("text", ""))
        final_report = "".join(buffett_content)
        # 控制台调试输出
        print("\n" + "=" * 50)
        print(f"【DEBUG-buffett 原始返回】\n{final_report}")
        print("=" * 50 + "\n")
        agent_results["buffett"] = final_report
        yield {"type": "status", "content": "巴菲特价值分析完成\n"}

    # 调用 Serenity 科技产业分析角色
    if "serenity" in agents_to_call:
        yield {"type": "thinking", "content": "> 正在生成【Serenity】产业科技分析...\n"}
        serenity_content = []
        for item in agent_system.evaluate_serenity_stream(code, name):
            if item["type"] == "delta":
                serenity_content.append(item.get("text", ""))
        final_report = "".join(serenity_content)
        # 控制台调试输出
        print("\n" + "=" * 50)
        print(f"【DEBUG-serenity 原始返回】\n{final_report}")
        print("=" * 50 + "\n")
        agent_results["serenity"] = final_report
        yield {"type": "status", "content": "Serenity 产业分析完成\n"}

    # 控制台输出所有角色汇总结果（调试用）
    print("\n" + "=" * 50)
    print(f"【DEBUG-全部角色结果汇总】\n{agent_results}")
    print("=" * 50 + "\n")

    # 对多角色结果进行整合并流式输出
    yield {"type": "status", "content": "\n--- 最终分析 ---\n"}
    yield from _stream_aggregated_response(llm, user_message, agent_results, agents_to_call, code, name)

    # 统一收尾提示语
    if len(agent_results) > 1:
        yield {"type": "summary", "content": "以上内容仅供参考，不构成投资建议。"}
    else:
        yield {"type": "summary", "content": "分析完成，仅供参考。"}

    yield {"type": "done"}

def _select_agents(llm: HelloAgentsLLM, message: str) -> list[str]:
    """路由决策：根据用户问题匹配并返回待调用角色列表"""
    try:
        prompt = AGENT_SELECTION_PROMPT.format(message=message)
        result = llm.invoke(
            [
                {
                    "role": "system",
                    "content": "你只输出路由关键字行，禁止开场白与解释。",
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=48,
            temperature=0,
        )
        parsed = _parse_route_line(result or "")
        if parsed:
            return parsed
    except Exception:
        pass

    # LLM路由异常时，使用本地关键词兜底匹配
    if any(kw in message for kw in ["段永平", "价值理念", "商业模式", "长期持股"]):
        return ["duanyongping"]
    if any(kw in message for kw in ["巴菲特", "价值投资", "护城河", "安全边际"]):
        return ["buffett"]
    if any(kw in message for kw in ["科技", "产业", "赛道", "技术", "行业前景"]):
        return ["serenity"]
    return []

def _parse_route_line(raw: str) -> list[str]:
    """解析LLM返回的路由文本，过滤格式符号并提取合法角色标识"""
    if not raw:
        return []
    line = raw.strip().splitlines()[0].strip()
    line = re.sub(r"^[`\s]+|[`\s]+$", "", line)
    line = line.lower()
    if line.startswith("```"):
        line = re.sub(r"^```\w*", "", line).strip("`").strip()
    for prefix in ("输出:", "输出：", "answer:", "agents:", "列表:", "列表："):
        if line.startswith(prefix):
            line = line[len(prefix) :].strip()
    tokens = [t.strip() for t in re.split(r"[,，;\s|]+", line) if t.strip()]
    # 合法角色白名单
    order = ("duanyongping", "buffett", "serenity")
    seen = set()
    out: list[str] = []
    for t in tokens:
        if t == "none":
            return []
        if t in order and t not in seen:
            seen.add(t)
            out.append(t)
    return out

def _stream_aggregated_response(
    llm: HelloAgentsLLM,
    message: str,
    agent_results: dict,
    agents_to_call: list[str],
    code: str,
    name: str,
) -> Iterator[dict]:
    """多角色分析结果整合、精简并流式输出"""
    # 仅单个角色：直接截断后返回原文
    if len(agents_to_call) == 1 and len(agent_results) == 1:
        key = agents_to_call[0]
        limit = {
            "duanyongping": COORD_DUAN_MAX_CHARS,
            "buffett": COORD_BUFFETT_MAX_CHARS,
            "serenity": COORD_SERENITY_MAX_CHARS,
        }.get(key, COORD_MERGE_SECTION_MAX_CHARS)
        result_text = list(agent_results.values())[0]
        yield {"type": "delta", "content": _hard_cap_text(result_text, limit)}
        return

    # 多个角色：调用LLM整合汇总内容
    stock_label = f"{name}({code})"
    summary_prompt = f"""用户问题: {message}

以下是不同投资视角针对 {stock_label} 的分析结果，请整合为一份清晰回答：

"""
    label_map = {
        "duanyongping": "段永平 价值视角",
        "buffett": "巴菲特 价值投资",
        "serenity": "Serenity 科技产业视角"
    }
    for agent_type, text in agent_results.items():
        label = label_map.get(agent_type, agent_type)
        body = (text or "").strip()
        if not body:
            body = "（该视角暂无有效分析内容）"
        body = _hard_cap_text(body, COORD_MERGE_SECTION_MAX_CHARS)
        summary_prompt += f"\n## {label}\n{body}\n"

    summary_prompt += f"""
请整合以上内容，结构清晰、语言简练，全文控制在约 {COORD_MERGE_OUTPUT_CHARS_HINT} 字以内。
"""
    try:
        messages = [
            {
                "role": "system",
                "content": f"你是金融分析总结助手，输出简练，总字数控制在 {COORD_MERGE_OUTPUT_CHARS_HINT} 字以内。"
            },
            {"role": "user", "content": summary_prompt},
        ]
        for chunk in llm.stream_invoke(
            messages,
            max_tokens=COORD_MERGE_MAX_TOKENS,
            temperature=0.2,
        ):
            if chunk:
                yield {"type": "delta", "content": chunk}
    except Exception:
        # 整合失败兜底：直接分段展示各角色原始内容
        for agent_type, text in agent_results.items():
            label = label_map.get(agent_type, agent_type)
            capped = _hard_cap_text(text or "", COORD_MERGE_SECTION_MAX_CHARS)
            yield {"type": "delta", "content": f"\n## {label}\n{capped}\n"}

def _handle_general(
    llm: HelloAgentsLLM,
    message: str,
    history: list,
    agent_system,
    stock_info: dict,
) -> Iterator[dict]:
    """通用对话处理：无匹配分析角色时的问答与引导"""
    code = stock_info.get("code", "")
    name = stock_info.get("name", "")
    if code or name:
        stock_label = f"{name}({code})" if name else code
        yield {"type": "emotional", "content": f"我看到您提到了 {stock_label}。\n\n"}
        yield {"type": "delta", "content": "我可以从 段永平、巴菲特、科技产业 三个视角为您做投资分析，请告诉我您想了解的方向。\n"}
    else:
        try:
            messages = [{"role": "system", "content": "你是股票分析助手，可从段永平、巴菲特、科技产业视角分析个股，请引导用户提供股票名称或代码。"}]
            for h in history[-6:]:
                messages.append(h)
            messages.append({"role": "user", "content": message})
            for chunk in llm.stream_invoke(messages):
                if chunk:
                    yield {"type": "delta", "content": chunk}
        except Exception:
            yield {"type": "delta", "content": "请提供具体股票名称或代码，我将从不同投资视角为您分析。"}

def _extract_stock_info(message: str, history: list) -> dict:
    """正则提取文本中的股票代码与股票名称"""
    info = {"code": "", "name": ""}
    code_match = re.search(r'[6|0|3]\d{5}', message)
    if code_match:
        info["code"] = code_match.group()
    name_patterns = [
        r'分析一下(\S+)',
        r'(贵州茅台|比亚迪|宁德时代|招商银行|中国平安|五粮液|万通发展)',
    ]
    for pattern in name_patterns:
        name_match = re.search(pattern, message)
        if name_match:
            info["name"] = name_match.group(1)
            break
    return info

def _agents_label(agents: list[str]) -> str:
    """将角色关键字转为中文名称，用于前端状态展示"""
    labels = {
        "duanyongping": "段永平视角",
        "buffett": "巴菲特价值投资",
        "serenity": "Serenity科技产业分析"
    }
    return " + ".join(labels.get(a, a) for a in agents) if agents else "无需调用角色"

def _hard_cap_text(text: str, max_chars: int) -> str:
    """文本硬截断：按指定字符长度精简内容，避免超长输出"""
    if max_chars <= 0 or not text:
        return text or ""
    t = text.strip()
    if len(t) <= max_chars:
        return t
    return truncate_at_natural_boundary(
        t, max_chars, "\n\n…（已达字数上限，略去后续）"
    )