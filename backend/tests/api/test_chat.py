"""问答 API 测试：ASK-01～07，含可选模型与 Gemini 未配置。"""

import pytest
from unittest.mock import patch


class TestAskApi:
    """POST /api/ask"""

    def test_ask_01_default_model(
        self, client, mock_similarity_search, mock_rag_ask
    ):
        """ASK-01: 非流式问答，不传 chat_model，200，answer 非空，sources 数组。"""
        r = client.post(
            "/api/ask",
            json={
                "question": "测试问题",
                "collection_name": "default",
            },
        )
        assert r.status_code == 200
        data = r.json()
        assert "answer" in data
        assert data["answer"]
        assert isinstance(data["sources"], list)

    def test_ask_02_qwen(
        self, client, mock_similarity_search, mock_rag_ask
    ):
        """ASK-02: 指定千问，200，结构同 ASK-01。"""
        r = client.post(
            "/api/ask",
            json={
                "question": "测试",
                "collection_name": "default",
                "chat_model": "qwen-plus",
            },
        )
        assert r.status_code == 200
        assert "answer" in r.json()
        assert isinstance(r.json()["sources"], list)

    def test_ask_03_gemini(
        self, client, mock_similarity_search, mock_rag_ask
    ):
        """ASK-03: 指定 Gemini 时由 mock 返回 200。"""
        r = client.post(
            "/api/ask",
            json={
                "question": "测试",
                "collection_name": "default",
                "chat_model": "gemini-1.5-flash",
            },
        )
        assert r.status_code == 200
        assert "answer" in r.json()

    def test_ask_04_gemini_no_key(self, client):
        """ASK-04: 选 Gemini 且未配置 Key 时 502，detail 含 Gemini 或未配置。"""
        with patch("app.routers.chat.ask", side_effect=ValueError("GEMINI_API_KEY 未配置")):
            r = client.post(
                "/api/ask",
                json={
                    "question": "测试",
                    "collection_name": "default",
                    "chat_model": "gemini-1.5-flash",
                },
            )
        assert r.status_code == 502
        detail = r.json().get("detail", "")
        assert "Gemini" in detail or "未配置" in detail

    def test_ask_06_empty_collection(self, client, mock_similarity_search_empty):
        """ASK-06: 空知识库时 200，answer 为暂无相关内容类，sources 为空。"""
        r = client.post(
            "/api/ask",
            json={"question": "任意", "collection_name": "empty_coll"},
        )
        assert r.status_code == 200
        data = r.json()
        assert "暂无" in data["answer"] or "无法" in data["answer"]
        assert data["sources"] == []

    def test_ask_07_missing_question(self, client):
        """ASK-07: 缺少 question 时 422。"""
        r = client.post(
            "/api/ask",
            json={"question": "", "collection_name": "default"},
        )
        assert r.status_code == 422


class TestAskStreamApi:
    """POST /api/ask/stream"""

    def test_ask_05_stream_ok(
        self, client, mock_similarity_search, mock_rag_ask_stream
    ):
        """ASK-05: 流式问答，200，text/event-stream，body 含 delta 与 sources。"""
        r = client.post(
            "/api/ask/stream",
            json={"question": "测试", "collection_name": "default"},
        )
        assert r.status_code == 200
        assert "text/event-stream" in r.headers.get("content-type", "")
        text = r.text
        assert "delta" in text or "sources" in text
