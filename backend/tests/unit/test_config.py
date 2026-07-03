"""配置单元测试：默认值、GEMINI_API_KEY 可为空。"""

import pytest
from app.config import get_settings, Settings


def test_settings_defaults():
    """环境变量缺失时使用默认值；GEMINI_API_KEY 默认为空不报错。"""
    s = Settings(_env_file=None)
    assert s.CHAT_MODEL == "qwen-plus"
    assert s.DEFAULT_CHAT_MODEL == "qwen-plus"
    assert s.GEMINI_API_KEY == "" or isinstance(s.GEMINI_API_KEY, str)
    assert s.CHUNK_SIZE == 768
    assert s.RETRIEVAL_TOP_K == 10
