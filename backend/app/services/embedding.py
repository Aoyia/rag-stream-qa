"""统一文本向量化服务，对接大模型抽象层与本地 BGE 模型。"""

import os

from langchain_core.embeddings import Embeddings
from langchain_community.embeddings import HuggingFaceEmbeddings
from app.config import get_settings
from app.services.llm.factory import LLMFactory

# 单例缓存，防止重复加载神经网络模型到内存中导致高频 IO 瓶颈
_local_embeddings_instance = None


def _get_local_embeddings(model_name: str) -> HuggingFaceEmbeddings:
    global _local_embeddings_instance
    if _local_embeddings_instance is None:
        _local_embeddings_instance = HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    return _local_embeddings_instance


class UnifiedEmbeddings(Embeddings):
    """统一实现 LangChain Embeddings 接口。

    支持调用云端 LLM 抽象层或运行本地轻量级模型 (bge)。
    """

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        settings = get_settings()
        if settings.EMBEDDING_PROVIDER == "local":
            local_emb = _get_local_embeddings(settings.EMBEDDING_MODEL)
            return local_emb.embed_documents(texts)

        llm = LLMFactory.get_llm(provider=settings.EMBEDDING_PROVIDER)
        return llm.get_embeddings(texts)

    def embed_query(self, text: str) -> list[float]:
        if not text:
            return []
        settings = get_settings()
        if settings.EMBEDDING_PROVIDER == "local":
            local_emb = _get_local_embeddings(settings.EMBEDDING_MODEL)
            return local_emb.embed_query(text)

        llm = LLMFactory.get_llm(provider=settings.EMBEDDING_PROVIDER)
        return llm.get_embedding(text)


def get_embedding_fn() -> UnifiedEmbeddings:
    """返回可在 Chroma / LangChain 中使用的 Embeddings 实例。"""
    return UnifiedEmbeddings()

