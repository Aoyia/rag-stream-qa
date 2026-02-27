"""千问 DashScope 文本向量化，供 Chroma / LangChain 使用。"""

from langchain_core.embeddings import Embeddings

import dashscope
from dashscope import TextEmbedding

from app.config import get_settings


def _call_embedding(texts: list[str]) -> list[list[float]]:
    settings = get_settings()
    if not settings.DASHSCOPE_API_KEY:
        raise ValueError("DASHSCOPE_API_KEY 未配置")
    dashscope.api_key = settings.DASHSCOPE_API_KEY

    batch_size = 25
    all_embeddings: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        resp = TextEmbedding.call(
            model=settings.EMBEDDING_MODEL,
            input=batch,
        )
        if resp.status_code != 200:
            raise RuntimeError(f"Embedding 调用失败: {resp.code} {resp.message}")
        for item in resp.output.get("embeddings", []):
            all_embeddings.append(item["embedding"])
    return all_embeddings


class DashScopeEmbeddings(Embeddings):
    """LangChain Embeddings 接口，内部调用 DashScope。"""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return _call_embedding(texts)

    def embed_query(self, text: str) -> list[float]:
        return _call_embedding([text])[0]


def get_embedding_fn() -> DashScopeEmbeddings:
    """返回可在 Chroma / LangChain 中使用的 Embeddings 实例。"""
    return DashScopeEmbeddings()
