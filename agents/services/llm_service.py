"""LLM服务模块"""

from typing import Optional
from hello_agents.core.llm import HelloAgentsLLM
from ..config import get_settings  # 直接用你的统一配置！

# 全局LLM单例
_llm_instance: Optional[HelloAgentsLLM] = None

def get_llm() -> HelloAgentsLLM:
    """获取LLM实例（单例模式）"""
    global _llm_instance

    if _llm_instance is None:
        # 从统一配置读取 ✅
        settings = get_settings()

        # 创建LLM
        _llm_instance = HelloAgentsLLM(
            model=settings.llm_model_id,
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            provider="auto",
            temperature=0.3,
            max_tokens=8192,
            timeout=settings.llm_timeout,
        )

        print("=" * 50)
        print("✅ LLM 初始化成功")
        print(f"   模型: {_llm_instance.model}")
        print(f"   超时: {settings.llm_timeout}s")
        print("=" * 50)

    return _llm_instance


def reset_llm():
    """重置LLM实例"""
    global _llm_instance
    _llm_instance = None