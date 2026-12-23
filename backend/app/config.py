"""应用配置：通过环境变量 / .env 文件注入（pydantic-settings）。"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ===== DeepSeek API =====
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # ===== 数据库 =====
    # 本地开发默认指向 localhost；容器内由 compose 注入指向服务名 db
    database_url: str = (
        "mysql+pymysql://root:root123@localhost:3306/deepseek_chat?charset=utf8mb4"
    )

    # ===== JWT 认证 =====
    jwt_secret: str = "dev-secret-key-please-change-in-production"
    jwt_expire_hours: int = 168  # token 有效期，默认 7 天


settings = Settings()