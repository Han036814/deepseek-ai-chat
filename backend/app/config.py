"""应用配置：通过环境变量 / .env 文件注入（pydantic-settings）。"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ===== LLM 服务（DeepSeek 官方 或 阿里云百炼等 OpenAI 兼容接口）=====
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # 逻辑模型名 → 服务商实际模型名映射（前端只传逻辑名，切换服务商无需改代码）
    # DeepSeek 官方默认值即逻辑名本身；百炼示例：MODEL_CHAT=qwen-plus, MODEL_REASONER=deepseek-v4.1-flash
    model_chat: str = "deepseek-chat"
    model_reasoner: str = "deepseek-reasoner"

    # ===== 数据库 =====
    # 本地开发默认指向 localhost；容器内由 compose 注入指向服务名 db
    database_url: str = (
        "mysql+pymysql://root:root123@localhost:3306/deepseek_chat?charset=utf8mb4"
    )

    # ===== JWT 认证 =====
    jwt_secret: str = "dev-secret-key-please-change-in-production"
    jwt_expire_hours: int = 168  # token 有效期，默认 7 天


settings = Settings()