import os
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置，从环境变量读取。"""

    # 千问 DashScope API Key（必填）
    DASHSCOPE_API_KEY: str = ""

    # LLM 统一抽象层配置
    LLM_PROVIDER: str = "qwen"
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = ""
    LLM_MODEL: str = ""

    EMBEDDING_PROVIDER: str = "local"

    # 千问模型（默认 qwen-plus 保证可用；百炼 qwen3.5-plus 可在 .env 设 CHAT_MODEL=qwen3.5-plus 及文档中的 base URL）
    CHAT_MODEL: str = "qwen-plus"
    # 请求未带 chat_model 时使用的默认对话模型（用于问答）
    DEFAULT_CHAT_MODEL: str = "qwen-plus"
    EMBEDDING_MODEL: str = "BAAI/bge-small-zh-v1.5"

    # Gemini API Key（可选，用于对话模型为 Gemini 时；从环境变量 GEMINI_API_KEY 读取，不要写死）
    GEMINI_API_KEY: str = ""

    # 向量库持久化目录
    CHROMA_PERSIST_DIR: str = "./data/chroma"

    # 上传文件临时目录
    UPLOAD_DIR: str = "./data/uploads"

    # 分块参数
    CHUNK_SIZE: int = 768
    CHUNK_OVERLAP: int = 128

    # 检索 top_k
    RETRIEVAL_TOP_K: int = 10

    # 会话历史数据库路径
    HISTORY_DB_PATH: str = "./data/history.db"

    # 多轮对话历史窗口大小（保留最近 N 轮）
    HISTORY_WINDOW_SIZE: int = 5

    class Config:
        env_file = str(Path(__file__).resolve().parent.parent / ".env")
        env_file_encoding = "utf-8"


def get_settings() -> Settings:
    return Settings()


def ensure_dirs(settings: Settings) -> None:
    base = Path(settings.CHROMA_PERSIST_DIR).resolve().parent
    Path(settings.CHROMA_PERSIST_DIR).mkdir(parents=True, exist_ok=True)
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    (base / "eval" / "sets").mkdir(parents=True, exist_ok=True)
    (base / "eval" / "runs").mkdir(parents=True, exist_ok=True)
