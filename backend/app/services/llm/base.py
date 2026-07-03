"""LLM 统一抽象基类。"""

from typing import Generator, List, Optional, Union


class BaseLLM:
    """所有 LLM 提供商均须实现的抽象基类。"""

    def chat(
        self,
        messages: List[dict],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> Union[str, Generator[dict, None, None]]:
        """
        统一对话接口。

        Args:
            messages: 格式为 [{"role": "user"/"assistant"/"system", "content": "..."}]
            temperature: 温度参数
            max_tokens: 最大生成 tokens 数
            stream: 是否开启流式生成

        Returns:
            若 stream=False，返回完整回答文本（str）；
            若 stream=True，返回生成器，生成格式为 {"delta": "..."} 
        """
        raise NotImplementedError

    def get_embedding(self, text: str) -> List[float]:
        """
        获取单条文本的向量嵌入值。
        """
        raise NotImplementedError

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        批量获取文本的向量嵌入值。
        默认进行循环处理，子类如果有高效的批量处理 API 可以进行重写。
        """
        return [self.get_embedding(t) for t in texts]
