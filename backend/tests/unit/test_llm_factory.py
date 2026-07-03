"""单元测试：LLM 统一抽象层与工厂。"""

import pytest
from unittest.mock import MagicMock, patch

from app.config import get_settings
from app.services.llm.factory import LLMFactory
from app.services.llm.openai_compatible import OpenAICompatibleLLM
from app.services.llm.gemini import GeminiLLM


def test_factory_resolves_qwen():
    """测试工厂能够正确实例化千问（OpenAICompatibleLLM）。"""
    mock_settings = MagicMock()
    mock_settings.LLM_PROVIDER = "qwen"
    mock_settings.DASHSCOPE_API_KEY = "mock-key"
    mock_settings.QWEN_API_KEY = ""
    mock_settings.QWEN_BASE_URL = ""
    mock_settings.LLM_API_KEY = ""
    mock_settings.LLM_BASE_URL = ""
    mock_settings.LLM_MODEL = ""
    mock_settings.CHAT_MODEL = "qwen-plus"
    mock_settings.EMBEDDING_MODEL = "text-embedding-v2"

    with patch("app.services.llm.factory.get_settings", return_value=mock_settings):
        llm = LLMFactory.get_llm()
        assert isinstance(llm, OpenAICompatibleLLM)
        assert llm.model == "qwen-plus"


def test_factory_resolves_gemini():
    """测试工厂能够正确实例化 Gemini（GeminiLLM）。"""
    mock_settings = MagicMock()
    mock_settings.LLM_PROVIDER = "gemini"
    mock_settings.GEMINI_API_KEY = "mock-key"
    mock_settings.LLM_API_KEY = ""
    mock_settings.LLM_BASE_URL = ""
    mock_settings.LLM_MODEL = ""

    with patch("app.services.llm.factory.get_settings", return_value=mock_settings):
        with patch("google.generativeai.configure") as mock_configure:
            llm = LLMFactory.get_llm()
            assert isinstance(llm, GeminiLLM)
            assert llm.model == "gemini-flash-latest"
            mock_configure.assert_called_once_with(api_key="mock-key")


def test_factory_smart_routing():
    """测试工厂能够根据传入的模型名称前缀自动路由到正确的大模型。"""
    mock_settings = MagicMock()
    mock_settings.LLM_PROVIDER = "qwen"
    mock_settings.DASHSCOPE_API_KEY = "mock-qwen-key"
    mock_settings.GEMINI_API_KEY = "mock-gemini-key"
    mock_settings.QWEN_API_KEY = ""
    mock_settings.QWEN_BASE_URL = ""
    mock_settings.LLM_API_KEY = ""
    mock_settings.LLM_BASE_URL = ""
    mock_settings.LLM_MODEL = ""
    mock_settings.CHAT_MODEL = "qwen-plus"
    mock_settings.EMBEDDING_MODEL = "text-embedding-v2"

    with patch("app.services.llm.factory.get_settings", return_value=mock_settings):
        with patch("google.generativeai.configure"):
            # 1. 传入 qwen-turbo，应路由至 OpenAI 兼容大模型
            llm_qwen = LLMFactory.get_llm(chat_model="qwen-turbo")
            assert isinstance(llm_qwen, OpenAICompatibleLLM)
            assert llm_qwen.model == "qwen-turbo"

            # 2. 传入 gemini-1.5-pro，应路由至 Gemini 适配器，且正确转换模型名称
            llm_gemini = LLMFactory.get_llm(chat_model="gemini-1.5-pro")
            assert isinstance(llm_gemini, GeminiLLM)
            assert llm_gemini.model == "gemini-1.5-pro"


def test_openai_compatible_chat_non_stream():
    """测试 OpenAICompatibleLLM 非流式对话调用。"""
    mock_client = MagicMock()
    mock_completion = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = "这是模拟的回答"
    mock_completion.choices = [mock_choice]
    mock_client.chat.completions.create.return_value = mock_completion

    with patch("openai.OpenAI", return_value=mock_client):
        llm = OpenAICompatibleLLM(api_key="mock-key", base_url="http://mock", model="qwen-plus")
        res = llm.chat(messages=[{"role": "user", "content": "你好"}], stream=False)
        assert res == "这是模拟的回答"
        mock_client.chat.completions.create.assert_called_once()


def test_openai_compatible_chat_stream():
    """测试 OpenAICompatibleLLM 流式对话分块生成。"""
    mock_client = MagicMock()
    mock_chunk1 = MagicMock()
    mock_chunk1.choices = [MagicMock()]
    mock_chunk1.choices[0].delta.content = "你"
    mock_chunk2 = MagicMock()
    mock_chunk2.choices = [MagicMock()]
    mock_chunk2.choices[0].delta.content = "好"
    
    mock_client.chat.completions.create.return_value = [mock_chunk1, mock_chunk2]

    with patch("openai.OpenAI", return_value=mock_client):
        llm = OpenAICompatibleLLM(api_key="mock-key", base_url="http://mock", model="qwen-plus")
        generator = llm.chat(messages=[{"role": "user", "content": "你好"}], stream=True)
        res_list = list(generator)
        assert res_list == [{"delta": "你"}, {"delta": "好"}]


def test_openai_compatible_chat_stream_reasoning():
    """测试 OpenAICompatibleLLM 支持官方 reasoning_content 字段的流式提取并包装 <think>。"""
    mock_client = MagicMock()

    # 第 1 帧：思考
    mock_chunk1 = MagicMock()
    mock_chunk1.choices = [MagicMock()]
    mock_chunk1.choices[0].delta.reasoning_content = "思考中"
    mock_chunk1.choices[0].delta.content = None

    # 第 2 帧：正式内容开始
    mock_chunk2 = MagicMock()
    mock_chunk2.choices = [MagicMock()]
    mock_chunk2.choices[0].delta.reasoning_content = None
    mock_chunk2.choices[0].delta.content = "回答内容"

    mock_client.chat.completions.create.return_value = [mock_chunk1, mock_chunk2]

    with patch("openai.OpenAI", return_value=mock_client):
        llm = OpenAICompatibleLLM(api_key="mock-key", base_url="http://mock", model="qwen-plus")
        generator = llm.chat(messages=[{"role": "user", "content": "你好"}], stream=True)
        res_list = list(generator)

        # 期望格式：在思考内容前后加上 <think> 标签，然后输出 content
        assert res_list == [
            {"delta": "<think>\n"},
            {"delta": "思考中"},
            {"delta": "\n</think>\n"},
            {"delta": "回答内容"}
        ]
