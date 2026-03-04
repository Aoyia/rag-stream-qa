"""仅检索 API 测试：RET-01～04。"""

import pytest
from unittest.mock import patch
from langchain_core.documents import Document


class TestRetrieveApi:
    """POST /api/retrieve"""

    def test_ret_01_ok(self, client, mock_similarity_search_with_scores):
        """RET-01: 检索成功，200，含 query、collection_name、top_k、documents。"""
        r = client.post(
            "/api/retrieve",
            json={"question": "测试问题", "collection_name": "default"},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["query"] == "测试问题"
        assert data["collection_name"] == "default"
        assert "top_k" in data
        assert isinstance(data["documents"], list)

    def test_ret_02_top_k(self, client):
        """RET-02: 指定 top_k=3，返回文档数 ≤ 3。"""
        with patch("app.services.store.similarity_search_with_scores") as m:
            m.return_value = [
                (Document(page_content="a", metadata={}), 0.9),
                (Document(page_content="b", metadata={}), 0.8),
            ]
            r = client.post(
                "/api/retrieve",
                json={
                    "question": "q",
                    "collection_name": "default",
                    "top_k": 3,
                },
            )
        assert r.status_code == 200
        assert len(r.json()["documents"]) <= 3

    def test_ret_03_empty(self, client, mock_similarity_search_with_scores_empty):
        """RET-03: 无命中时 200，documents 为空。"""
        r = client.post(
            "/api/retrieve",
            json={"question": "无关问题", "collection_name": "empty"},
        )
        assert r.status_code == 200
        assert r.json()["documents"] == []

    def test_ret_04_missing_question(self, client):
        """RET-04: 缺少 question 时 422。"""
        r = client.post(
            "/api/retrieve",
            json={"question": "", "collection_name": "default"},
        )
        assert r.status_code == 422
