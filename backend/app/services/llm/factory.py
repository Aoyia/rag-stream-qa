"""LLM 工厂类，负责根据配置和入参构建具体的 LLM 实例。"""

from app.config import get_settings
from app.services.llm.base import BaseLLM
from app.services.llm.openai_compatible import OpenAICompatibleLLM
from app.services.llm.gemini import GeminiLLM


class LLMFactory:
    """LLM 服务工厂。"""

    @staticmethod
    def get_llm(provider: str | None = None, chat_model: str | None = None) -> BaseLLM:
        """
        获取 LLM 实例。

        Args:
            provider: 指定提供商。如果传入 None，将根据 chat_model 前缀自动智能识别，或回退至默认配置。
            chat_model: 指定模型名称（如 qwen-plus, gemini-1.5-flash）。
        """
        settings = get_settings()

        effective_provider = (provider or "").strip().lower()
        effective_model = (chat_model or "").strip()

        # 根据模型名前缀实现智能路由
        if effective_model:
            model_lower = effective_model.lower()
            if model_lower.startswith("gemini"):
                effective_provider = "gemini"
            elif model_lower.startswith("qwen"):
                effective_provider = "qwen"

        # 如果没有指定（也未识别出），则回退使用默认设置
        if not effective_provider:
            effective_provider = settings.LLM_PROVIDER.strip().lower()

        if effective_provider == "qwen":
            # 兼容读取 QWEN_API_KEY 或旧版 DASHSCOPE_API_KEY
            qwen_api_key = getattr(settings, "QWEN_API_KEY", "")
            api_key = settings.LLM_API_KEY or qwen_api_key or settings.DASHSCOPE_API_KEY
            if not api_key:
                raise ValueError("未配置千问 (DashScope) API Key")

            qwen_base_url = getattr(settings, "QWEN_BASE_URL", "")
            base_url = settings.LLM_BASE_URL or qwen_base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1"

            model = effective_model or settings.LLM_MODEL or settings.CHAT_MODEL
            return OpenAICompatibleLLM(
                api_key=api_key,
                base_url=base_url,
                model=model,
                embedding_model=settings.EMBEDDING_MODEL,
            )

        elif effective_provider == "gemini":
            api_key = settings.LLM_API_KEY or settings.GEMINI_API_KEY
            if not api_key:
                raise ValueError("未配置 Gemini API Key")

            model = effective_model or settings.LLM_MODEL or "gemini-flash-latest"
            return GeminiLLM(
                api_key=api_key,
                model=model,
                embedding_model=settings.EMBEDDING_MODEL,
            )

        elif effective_provider == "ollama":
            api_key = settings.LLM_API_KEY or "ollama"
            base_url = settings.LLM_BASE_URL or "http://localhost:11434/v1"
            model = effective_model or settings.LLM_MODEL or "llama3"
            return OpenAICompatibleLLM(
                api_key=api_key,
                base_url=base_url,
                model=model,
                embedding_model=settings.EMBEDDING_MODEL,
            )

        else:
            # 针对其他通用的 OpenAI 兼容大模型（如 DeepSeek、OpenAI 原生等）
            api_key = settings.LLM_API_KEY
            base_url = settings.LLM_BASE_URL
            model = effective_model or settings.LLM_MODEL

            if not api_key or not base_url:
                raise ValueError(
                    f"未配置通用 OpenAI 兼容模型 API Key 或 Base URL。当前不支持的 Provider: {effective_provider}"
                )

            return OpenAICompatibleLLM(
                api_key=api_key,
                base_url=base_url,
                model=model,
                embedding_model=settings.EMBEDDING_MODEL,
            )
