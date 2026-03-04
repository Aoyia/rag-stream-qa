"""Gemini 对话：非流式与流式生成。API Key 从环境变量 GEMINI_API_KEY 读取，不要写死。"""

import google.generativeai as genai

from app.config import get_settings


def _resolve_model(model: str | None) -> str:
    """
    解析模型名：免费试用接口使用 gemini-flash-latest（v1beta/models/gemini-flash-latest:generateContent）。
    """
    if model and model.strip():
        name = model.strip()
        # 兼容前端传的 1.5-flash 等，统一用试用接口支持的名称
        if name in ("gemini-1.5-flash", "gemini-1.5-flash-latest"):
            return "gemini-flash-latest"
        return name
    return "gemini-flash-latest"


def _messages_to_system_and_user(messages: list[dict]) -> tuple[str | None, str]:
    """
    将 rag 的 _build_messages 格式转为 (system_content?, user_content)。
    格式为 [{"role":"system","content":"..."}, {"role":"user","content":"..."}]
    """
    system_content: str | None = None
    user_parts: list[str] = []
    for m in messages:
        role = (m.get("role") or "").strip().lower()
        content = (m.get("content") or "").strip()
        if not content:
            continue
        if role == "system":
            system_content = content
        elif role == "user":
            user_parts.append(content)
    user_content = "\n\n".join(user_parts) if user_parts else ""
    return system_content, user_content


def chat(messages: list[dict], model: str | None = None) -> str:
    """
    非流式：输入 messages（与 rag._build_messages 格式一致），输出 answer 字符串。
    未配置 GEMINI_API_KEY 时抛出 ValueError。
    """
    settings = get_settings()
    if not (settings.GEMINI_API_KEY or "").strip():
        raise ValueError("GEMINI_API_KEY 未配置，无法使用 Gemini 对话")
    genai.configure(api_key=settings.GEMINI_API_KEY.strip())

    model_name = _resolve_model(model)
    system_content, user_content = _messages_to_system_and_user(messages)
    if not user_content:
        return ""

    if system_content:
        generative_model = genai.GenerativeModel(model_name, system_instruction=system_content)
    else:
        generative_model = genai.GenerativeModel(model_name)
    response = generative_model.generate_content(user_content)
    if not response or not response.text:
        return ""
    return response.text


def chat_stream(messages: list[dict], model: str | None = None):
    """
    流式：输入 messages，流式 yield 每段文本 delta（str）。
    每步 yield {"delta": text}，与现有 rag 流式格式一致。
    未配置 GEMINI_API_KEY 时抛出 ValueError。
    """
    settings = get_settings()
    if not (settings.GEMINI_API_KEY or "").strip():
        raise ValueError("GEMINI_API_KEY 未配置，无法使用 Gemini 对话")
    genai.configure(api_key=settings.GEMINI_API_KEY.strip())

    model_name = _resolve_model(model)
    system_content, user_content = _messages_to_system_and_user(messages)
    if not user_content:
        return

    if system_content:
        generative_model = genai.GenerativeModel(model_name, system_instruction=system_content)
    else:
        generative_model = genai.GenerativeModel(model_name)
    stream = generative_model.generate_content(user_content, stream=True)
    for chunk in stream:
        if chunk.text:
            yield {"delta": chunk.text}
