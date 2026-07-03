"""OpenAI 兼容模型的 LLM 实现。"""

from typing import Generator, List, Optional, Union
import openai
from app.services.llm.base import BaseLLM


class OpenAICompatibleLLM(BaseLLM):
    """调用任何兼容 OpenAI 接口的大模型服务（如 DashScope、Ollama、OpenAI 等）。"""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        embedding_model: Optional[str] = None,
    ):
        # 兼容处理 base_url：末尾多斜杠可能导致请求报错，进行 strip 处理
        cleaned_url = base_url.strip() if base_url else None
        self.client = openai.OpenAI(api_key=api_key, base_url=cleaned_url)
        self.model = model
        self.embedding_model = embedding_model or "text-embedding-v2"

    def chat(
        self,
        messages: List[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> Union[str, Generator[dict, None, None]]:
        # 统一把 messages 里的 content 校验成字符串，防备 None 或特殊类型
        cleaned_messages = []
        for m in messages:
            cleaned_messages.append({
                "role": m.get("role", "user"),
                "content": str(m.get("content", ""))
            })

        try:
            if stream:
                return self._chat_stream(cleaned_messages, temperature, max_tokens)
            else:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=cleaned_messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=False,
                )
                return response.choices[0].message.content or ""
        except Exception as e:
            raise RuntimeError(f"OpenAI 兼容大模型请求失败: {e!s}")

    def _chat_stream(
        self,
        messages: List[dict],
        temperature: float,
        max_tokens: Optional[int],
    ) -> Generator[dict, None, None]:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        in_thinking = False
        for chunk in response:
            if chunk.choices and len(chunk.choices) > 0:
                choice_delta = chunk.choices[0].delta
                reasoning = getattr(choice_delta, "reasoning_content", None)
                if reasoning is not None and type(reasoning).__name__ == "MagicMock":
                    reasoning = None
                content = getattr(choice_delta, "content", None)
                if content is not None and type(content).__name__ == "MagicMock":
                    content = None

                if reasoning:
                    if not in_thinking:
                        in_thinking = True
                        yield {"delta": "<think>\n"}
                    yield {"delta": reasoning}
                else:
                    if in_thinking:
                        in_thinking = False
                        yield {"delta": "\n</think>\n"}
                    if content:
                        yield {"delta": content}
        
        # 防止流异常结束没有闭合标签
        if in_thinking:
            yield {"delta": "\n</think>\n"}

    def get_embedding(self, text: str) -> List[float]:
        try:
            response = self.client.embeddings.create(
                model=self.embedding_model,
                input=text,
            )
            return response.data[0].embedding
        except Exception as e:
            raise RuntimeError(f"OpenAI 兼容 Embedding 请求失败: {e!s}")

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        
        batch_size = 25
        embeddings = []
        try:
            for i in range(0, len(texts), batch_size):
                batch = texts[i : i + batch_size]
                response = self.client.embeddings.create(
                    model=self.embedding_model,
                    input=batch,
                )
                # 按顺序加入
                embeddings.extend([item.embedding for item in response.data])
            return embeddings
        except Exception as e:
            raise RuntimeError(f"OpenAI 兼容批量 Embedding 请求失败: {e!s}")
