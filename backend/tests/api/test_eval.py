"""评估 API 测试：EVAL-01～04。"""

import pytest
from unittest.mock import patch

from langchain_core.documents import Document


class TestEvalSetsApi:
    """GET /api/eval/sets"""

    def test_eval_01_list_ok(self, client):
        """EVAL-01: 获取评估集列表，200，数组元素含 name、file。"""
        r = client.get("/api/eval/sets")
        assert r.status_code == 200
        data = r.json()
        assert "sets" in data
        assert isinstance(data["sets"], list)
        for item in data["sets"]:
            assert "name" in item
            assert "file" in item

    def test_eval_04_empty_sets_ok(self, client):
        """EVAL-04: 无评估集文件时 200，sets 可为空。"""
        r = client.get("/api/eval/sets")
        assert r.status_code == 200
        assert "sets" in r.json()


class TestEvalRunApi:
    """POST /api/eval/run"""

    def test_eval_02_run_ok(self, client):
        """EVAL-02: 运行评估成功，200，含 set_name、total_cases、summary、details。"""
        # 使用已有 lowcode-v1 或最小集；mock store 与 rag 避免真实调用
        doc = Document(page_content="内容", metadata={"source": "/path/rule-engine执行数字计算的精度处理-掘金.md"})
        with patch("app.services.eval_service.store.similarity_search_with_scores") as store_m:
            store_m.return_value = [(doc, 0.9)]
            with patch("app.services.eval_service.rag.ask") as rag_m:
                rag_m.return_value = ("答案包含精度与BigDecimal", [])
                r = client.post(
                    "/api/eval/run",
                    json={"set_name": "lowcode-v1", "collection_name": "default"},
                )
        assert r.status_code == 200
        data = r.json()
        assert data["set_name"] == "lowcode-v1"
        assert "total_cases" in data
        assert "summary" in data
        assert "hit_at_k_rate" in data["summary"]
        assert "mrr" in data["summary"]
        assert "point_pass_rate" in data["summary"]
        assert isinstance(data["details"], list)

    def test_eval_03_invalid_set_name(self, client):
        """EVAL-03: 无效 set_name 时 404 或 400。"""
        r = client.post(
            "/api/eval/run",
            json={"set_name": "nonexistent-set-xyz-123", "collection_name": "default"},
        )
        assert r.status_code in (400, 404)
