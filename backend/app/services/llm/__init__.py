"""LLM 统一抽象服务导出。"""

from app.services.llm.base import BaseLLM
from app.services.llm.factory import LLMFactory

__all__ = ["BaseLLM", "LLMFactory"]
