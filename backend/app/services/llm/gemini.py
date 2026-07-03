"""Gemini 模型的 LLM 实现。"""

from typing import Generator, List, Optional, Union
import google.generativeai as genai
from app.services.llm.base import BaseLLM


class GeminiLLM(BaseLLM):
    """Google Gemini 大模型适配器。"""

    def __init__(self, api_key: str, model: str, embedding_model: Optional[str] = None):
        self.api_key = api_key.strip()
        self.model = self._resolve_model(model)
        self.embedding_model = embedding_model or "models/embedding-001"
        genai.configure(api_key=self.api_key)

    def _resolve_model(self, model: str | None) -> str:
        if model and model.strip():
            name = model.strip()
            # 兼容前端传的名称，统一用试用接口支持的名称
            if name in ("gemini-1.5-flash", "gemini-1.5-flash-latest"):
                return "gemini-flash-latest"
            return name
        return "gemini-flash-latest"

    def _messages_to_system_and_user(self, messages: List[dict]) -> tuple[Optional[str], str]:
        system_content: Optional[str] = None
        user_parts: List[str] = []
        for m in messages:
            role = (m.get("role") or "").strip().lower()
            content = (m.get("content") or "").strip()
            if not content:
                continue
            if role == "system":
                system_content = content
            elif role == "user":
                user_parts.append(content)
        user_content = "\n\n".join(user_parts) if user_parts else ""
        return system_content, user_content

    def chat(
        self,
        messages: List[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> Union[str, Generator[dict, None, None]]:
        system_content, user_content = self._messages_to_system_and_user(messages)
        if not user_content:
            return ""

        generation_config = {
            "temperature": temperature,
        }
        if max_tokens:
            generation_config["max_output_tokens"] = max_tokens

        try:
            if system_content:
                generative_model = genai.GenerativeModel(self.model, system_instruction=system_content)
            else:
                generative_model = genai.GenerativeModel(self.model)

            if stream:
                return self._chat_stream(generative_model, user_content, generation_config)
            else:
                response = generative_model.generate_content(
                    user_content,
                    generation_config=generation_config,
                )
                if not response or not response.text:
                    return ""
                return response.text
        except Exception as e:
            raise RuntimeError(f"Gemini 请求失败: {e!s}")

    def _chat_stream(
        self,
        generative_model: genai.GenerativeModel,
        user_content: str,
        generation_config: dict,
    ) -> Generator[dict, None, None]:
        response_stream = generative_model.generate_content(
            user_content,
            generation_config=generation_config,
            stream=True,
        )
        for chunk in response_stream:
            try:
                # 捕获可能的 API 安全过滤等引起的 text 字段访问异常
                text = chunk.text
                if text:
                    yield {"delta": text}
            except Exception as e:
                yield {"delta": f"\n[Gemini 流读取受限: {e!s}]"}

    def get_embedding(self, text: str) -> List[float]:
        try:
            result = genai.embed_content(
                model=self.embedding_model,
                content=text,
            )
            return result["embedding"]
        except Exception as e:
            raise RuntimeError(f"Gemini Embedding 获取失败: {e!s}")

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        try:
            result = genai.embed_content(
                model=self.embedding_model,
                content=texts,
            )
            return result["embedding"]
        except Exception as e:
            raise RuntimeError(f"Gemini 批量 Embedding 获取失败: {e!s}")
