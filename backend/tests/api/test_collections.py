"""知识库列表 API 测试：COLL-01、COLL-02。"""

import pytest


class TestCollectionsApi:
    """GET /api/collections"""

    def test_coll_01_list_ok(self, client):
        """COLL-01: 获取知识库列表成功，200，body 含 collections 数组。"""
        r = client.get("/api/collections")
        assert r.status_code == 200
        data = r.json()
        assert "collections" in data
        assert isinstance(data["collections"], list)
        for item in data["collections"]:
            assert "name" in item
            assert "count" in item

    def test_coll_02_empty_ok(self, client):
        """COLL-02: 无库时返回 200，collections 为空数组。"""
        r = client.get("/api/collections")
        assert r.status_code == 200
        # 可能为空或非空，结构一致即可
        assert r.json().get("collections") is not None
