"""Pydantic 模型单元测试：AskBody、RetrieveBody、EvalRunRequest。"""

import pytest
from pydantic import ValidationError

from app.models import AskBody, RetrieveBody, EvalRunRequest


class TestAskBody:
    """AskBody 含 chat_model 可选。"""

    def test_question_required(self):
        with pytest.raises(ValidationError):
            AskBody(question="")

    def test_chat_model_optional(self):
        b = AskBody(question="q", collection_name="default")
        assert b.chat_model is None

    def test_chat_model_set(self):
        b = AskBody(question="q", chat_model="gemini-1.5-flash")
        assert b.chat_model == "gemini-1.5-flash"


class TestRetrieveBody:
    """RetrieveBody 必填与默认。"""

    def test_question_required(self):
        with pytest.raises(ValidationError):
            RetrieveBody(question="")

    def test_collection_default(self):
        b = RetrieveBody(question="q")
        assert b.collection_name == "default"

    def test_top_k_optional(self):
        b = RetrieveBody(question="q", top_k=3)
        assert b.top_k == 3


class TestEvalRunRequest:
    """EvalRunRequest 必填与默认。"""

    def test_set_name_required(self):
        with pytest.raises(ValidationError):
            EvalRunRequest()

    def test_set_name_and_defaults(self):
        b = EvalRunRequest(set_name="lowcode-v1")
        assert b.set_name == "lowcode-v1"
        assert b.top_k is None
        assert b.collection_name is None
