"""RAG 模块单元测试：_build_messages。"""

import pytest
from langchain_core.documents import Document

from app.services.rag import _build_messages


class TestBuildMessages:
    """_build_messages 输出格式。"""

    def test_contains_system_and_user(self):
        docs = [Document(page_content="参考段落", metadata={})]
        msgs = _build_messages("用户问题", docs)
        assert len(msgs) == 2
        assert msgs[0]["role"] == "system"
        assert msgs[1]["role"] == "user"
        assert "用户问题" in msgs[1]["content"]
        assert "参考段落" in msgs[1]["content"]

