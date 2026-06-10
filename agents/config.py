"""配置管理模块
全局配置（Key、环境、模型参数）
"""
import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Settings(BaseSettings):
    """股票分析系统配置"""

    # 应用基本配置
    app_name: str = "股票多智能体分析系统"
    app_version: str = "1.0.0"
    debug: bool = False

    # 服务器配置
    host: str = "0.0.0.0"
    port: int = 8000

    # CORS 配置
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    # --------------------------
    # 股票数据接口 KEY
    # --------------------------
    mx_apikey: str = ""

    # --------------------------
    # LLM 全局配置（统一命名）
    # --------------------------
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model_id: str = ""
    llm_timeout: int = 180
    llm_temperature: float = 0.3

    # --------------------------
    # 巴菲特 Agent 专属配置
    # --------------------------
    buffett_max_reflections: int = 0
    # Serenity 硬核科技供应链Agent
    serenity_max_reflections: int = 1
    # 融合联合评审轮数
    fusion_role_max_reflections: int = 1
    # --------------------------
    # 日志
    # --------------------------
    log_level: str = "INFO"
    #skill
    mx_search_module_path: str = "skills.mx-finance-search.scripts.get_data"
    mx_data_module_path: str = "skills.mx-finance-data.scripts.get_data"
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"

    def get_cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(',')]


# 全局单例
settings = Settings()

def get_settings() -> Settings:
    """获取全局单例配置（统一风格）"""
    return settings


def validate_config():
    """检查核心配置是否完整"""
    errors = []
    if not settings.mx_apikey:
        errors.append("❌ MX_APIKEY 未配置")
    if not settings.llm_api_key:
        errors.append("❌ LLM_API_KEY 未配置")

    if errors:
        raise ValueError("\n".join(errors))


def print_config():
    """打印启动配置"""
    print("=" * 50)
    print(f"📌 系统名称: {settings.app_name}")
    print(f"📌 股票数据密钥: {'已配置' if settings.mx_apikey else '未配置'}")
    print(f"📌 LLM 模型: {settings.llm_model_id}")
    print(f"📌 反思次数: {settings.buffett_max_reflections}")
    print("=" * 50)