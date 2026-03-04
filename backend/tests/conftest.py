"""pytest 公共 fixtures：TestClient、mock 检索与对话。"""

import pytest
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient
from langchain_core.documents import Document

from app.main import app


@pytest.fixture
def client():
    """FastAPI TestClient。"""
    return TestClient(app)


@pytest.fixture
def mock_docs():
    """模拟检索到的文档，供 ask/retrieve 等测试使用。"""
    return [
        Document(page_content="规则引擎中数字计算可用 BigDecimal 处理精度。", metadata={"source": "/path/to/doc.md"}),
    ]


@pytest.fixture
def mock_similarity_search(mock_docs):
    """patch rag 内使用的 similarity_search，返回固定文档，避免依赖 Chroma。"""
    with patch("app.services.rag.similarity_search") as m:
        m.return_value = mock_docs
        yield m


@pytest.fixture
def mock_similarity_search_empty():
    """patch rag 内 similarity_search 返回空列表（无命中）。"""
    with patch("app.services.rag.similarity_search") as m:
        m.return_value = []
        yield m


@pytest.fixture
def mock_similarity_search_with_scores(mock_docs):
    """patch store.similarity_search_with_scores 返回 (doc, score)。"""
    with patch("app.services.store.similarity_search_with_scores") as m:
        m.return_value = [(mock_docs[0], 0.9)]
        yield m


@pytest.fixture
def mock_similarity_search_with_scores_empty():
    """patch store.similarity_search_with_scores 返回空。"""
    with patch("app.services.store.similarity_search_with_scores") as m:
        m.return_value = []
        yield m


@pytest.fixture
def mock_rag_ask():
    """patch 路由层使用的 rag.ask，返回固定答案与来源，不调千问/Gemini。"""
    with patch("app.routers.chat.ask") as m:
        m.return_value = ("测试回答内容", [{"path": "/path/to/doc.md", "snippet": "规则引擎中数字计算..."}])
        yield m


@pytest.fixture
def mock_rag_ask_stream():
    """patch 路由层使用的 rag.ask_stream，不调千问/Gemini。"""
    def _gen():
        yield {"delta": "测试"}
        yield {"sources": [{"path": "/path/to/doc.md", "snippet": "规则引擎中数字计算..."}]}
    with patch("app.routers.chat.ask_stream") as m:
        m.return_value = _gen()
        yield m


@pytest.fixture
def mock_eval_store_and_rag():
    """评估运行时的 store 与 rag mock：一条命中、答案通过。"""
    doc = Document(page_content="内容", metadata={"source": "/any/fake-doc.md"})
    with patch("app.services.eval_service.store.similarity_search_with_scores") as store_m:
        store_m.return_value = [(doc, 0.9)]
        with patch("app.services.eval_service.rag.ask") as rag_m:
            rag_m.return_value = ("答案包含要点", [])
            yield store_m, rag_m
