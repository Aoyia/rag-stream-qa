"""Chroma 向量库封装：按 collection 存储与检索。"""

import chromadb
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings
from app.services.embedding import get_embedding_fn

# 模块级单例：复用 Chroma 客户端，避免高频创建导致文件锁冲突
_chroma_client = None


def _get_chroma_client():
    global _chroma_client
    if _chroma_client is None:
        settings = get_settings()
        _chroma_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
    return _chroma_client


def _get_splitter(chunk_size: int | None = None, chunk_overlap: int | None = None):
    s = get_settings()
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size or s.CHUNK_SIZE,
        chunk_overlap=chunk_overlap or s.CHUNK_OVERLAP,
        separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""],
    )


def get_store(collection_name: str, persist_directory: str | None = None):
    """获取或创建指定名称的 Chroma 集合，复用单例客户端。"""
    embedding_fn = get_embedding_fn()
    if persist_directory:
        # 自定义目录时不复用单例
        return Chroma(
            collection_name=collection_name,
            embedding_function=embedding_fn,
            persist_directory=persist_directory,
        )
    return Chroma(
        collection_name=collection_name,
        embedding_function=embedding_fn,
        client=_get_chroma_client(),
    )


def add_documents(
    collection_name: str,
    documents: list[Document],
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> int:
    """分块并写入 Chroma，返回写入的 chunk 数。"""
    store = get_store(collection_name)
    splitter = _get_splitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks = splitter.split_documents(documents)
    if not chunks:
        return 0
    store.add_documents(chunks)
    return len(chunks)


def similarity_search(
    collection_name: str, query: str, k: int | None = None
) -> list[Document]:
    """相似检索，返回 Document 列表。"""
    settings = get_settings()
    store = get_store(collection_name)
    top_k = k or settings.RETRIEVAL_TOP_K
    return store.similarity_search(query, k=top_k)


def similarity_search_with_scores(
    collection_name: str, query: str, k: int | None = None
) -> list[tuple[Document, float]]:
    """相似检索并返回相似度分数，供评估与调试。"""
    settings = get_settings()
    store = get_store(collection_name)
    top_k = k or settings.RETRIEVAL_TOP_K
    return store.similarity_search_with_score(query, k=top_k)


def list_collections() -> list[tuple[str, int]]:
    """列出所有 collection 及其文档数。"""
    client = _get_chroma_client()
    result = []
    for c in client.list_collections():
        result.append((c.name, c.count()))
    return result


def delete_collection(collection_name: str) -> None:
    """删除指定知识库（collection），清空其所有数据。之后可重新接入。"""
    client = _get_chroma_client()
    client.delete_collection(collection_name)


def list_documents(collection_name: str) -> list[dict]:
    """获取指定知识库下的所有文档列表（按 source 分组）。

    返回 [{"source": str, "chunk_count": int}, ...]
    """
    store = get_store(collection_name)
    # 获取所有数据
    try:
        data = store.get()
    except Exception:
        return []

    metadatas = data.get("metadatas", []) or []

    # 按 source 分组统计
    source_counts: dict[str, int] = {}
    for meta in metadatas:
        if meta and "source" in meta:
            source = meta["source"]
            source_counts[source] = source_counts.get(source, 0) + 1

    return [
        {"source": source, "chunk_count": count}
        for source, count in sorted(source_counts.items())
    ]


def delete_document(collection_name: str, source: str) -> int:
    """从知识库中删除指定 source 的所有 chunk，返回删除的数量。"""
    store = get_store(collection_name)
    try:
        # 先获取匹配的 ids
        data = store.get(where={"source": source})
        ids = data.get("ids", []) or []
        if not ids:
            return 0

        # 删除这些 ids
        store.delete(ids=ids)
        return len(ids)
    except Exception:
        return 0
