"""Chroma 向量库封装：按 collection 存储与检索。"""

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings
from app.services.embedding import get_embedding_fn


def _get_splitter():
    s = get_settings()
    return RecursiveCharacterTextSplitter(
        chunk_size=s.CHUNK_SIZE,
        chunk_overlap=s.CHUNK_OVERLAP,
        separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""],
    )


def get_store(collection_name: str, persist_directory: str | None = None):
    """获取或创建指定名称的 Chroma 集合。"""
    settings = get_settings()
    persist = persist_directory or settings.CHROMA_PERSIST_DIR
    embedding_fn = get_embedding_fn()
    return Chroma(
        collection_name=collection_name,
        embedding_function=embedding_fn,
        persist_directory=persist,
    )


def add_documents(collection_name: str, documents: list[Document]) -> int:
    """分块并写入 Chroma，返回写入的 chunk 数。"""
    store = get_store(collection_name)
    splitter = _get_splitter()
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
    """列出所有 collection 及其文档数（通过 Chroma 持久化目录）。"""
    import chromadb

    settings = get_settings()
    client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
    result = []
    for c in client.list_collections():
        result.append((c.name, c.count()))
    return result


def delete_collection(collection_name: str) -> None:
    """删除指定知识库（collection），清空其所有数据。之后可重新接入。"""
    import chromadb

    settings = get_settings()
    client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
    client.delete_collection(collection_name)
