"""RAG 模块单元测试：_is_gemini、_build_messages。"""

import pytest
from langchain_core.documents import Document

from app.services.rag import _is_gemini, _build_messages


class TestIsGemini:
    """_is_gemini 分支与约定。"""

    def test_none_false(self):
        assert _is_gemini(None) is False

    def test_empty_string_false(self):
        assert _is_gemini("") is False

    def test_qwen_plus_false(self):
        assert _is_gemini("qwen-plus") is False

    def test_qwen_turbo_false(self):
        assert _is_gemini("qwen-turbo") is False

    def test_gemini_true(self):
        assert _is_gemini("gemini") is True

    def test_gemini_flash_true(self):
        assert _is_gemini("gemini-1.5-flash") is True

    def test_gemini_pro_true(self):
        assert _is_gemini("gemini-1.5-pro") is True

    def test_whitespace_stripped(self):
        assert _is_gemini("  gemini-1.5-flash  ") is True


class TestBuildMessages:
    """_build_messages 输出格式。"""

    def test_contains_system_and_user(self):
        docs = [Document(page_content="参考段落", metadata={})]
        msgs = _build_messages("用户问题", docs)
        assert len(msgs) == 2
        assert msgs[0]["role"] == "system"
        assert "参考内容" in msgs[0]["content"] or "参考段落" in msgs[0]["content"]
        assert msgs[1]["role"] == "user"
        assert "用户问题" in msgs[1]["content"]
        assert "参考段落" in msgs[1]["content"]
