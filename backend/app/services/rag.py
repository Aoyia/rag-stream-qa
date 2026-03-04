"""RAG 问答：检索 + 千问或 Gemini 生成。"""

import dashscope
from dashscope import Generation

from app.config import get_settings
from app.services.store import similarity_search
from app.services import gemini as gemini_service

SYSTEM_PROMPT = """你是一个基于知识库的问答助手。请严格根据下面提供的「参考内容」回答用户问题。
如果参考内容中没有相关信息，请明确说「根据当前知识库无法回答」，不要编造内容。
回答请简洁、准确，必要时可引用来源。"""


def _build_messages(question: str, context_docs: list) -> list[dict]:
    context = "\n\n---\n\n".join(
        d.page_content for d in context_docs
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"【参考内容】\n{context}\n\n【用户问题】\n{question}"},
    ]


def _is_gemini(chat_model: str | None) -> bool:
    """约定：chat_model 为 gemini / gemini-1.5-flash / gemini-1.5-pro 等时走 Gemini。"""
    if not chat_model or not isinstance(chat_model, str):
        return False
    return chat_model.strip().lower().startswith("gemini")


def ask(question: str, collection_name: str = "default", top_k: int | None = None, chat_model: str | None = None) -> tuple[str, list[dict]]:
    """
    执行 RAG 问答。返回 (answer, sources)。
    sources 为 [{"path": str, "snippet": str}, ...]
    chat_model 为 None 或 qwen 系列用千问；为 gemini 系列用 Gemini。
    """
    settings = get_settings()
    effective_model = (chat_model or "").strip() or settings.DEFAULT_CHAT_MODEL

    docs = similarity_search(collection_name, question, k=top_k)
    if not docs:
        return "当前知识库暂无相关内容，无法基于已有资料回答。请先接入文档。", []

    messages = _build_messages(question, docs)

    if _is_gemini(effective_model):
        answer = gemini_service.chat(messages, model=effective_model)
        return answer, _sources_from_docs(docs)
    # 千问
    if not settings.DASHSCOPE_API_KEY:
        raise ValueError("DASHSCOPE_API_KEY 未配置")
    dashscope.api_key = settings.DASHSCOPE_API_KEY
    resp = Generation.call(
        model=settings.CHAT_MODEL,
        messages=messages,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"千问调用失败: {resp.code} {resp.message}")
    output = getattr(resp, "output", None)
    if output is None:
        raise RuntimeError("千问返回无 output，请检查模型与 API")
    answer = getattr(output, "text", None) or ""
    if not answer:
        choices = getattr(output, "choices", None) or []
        if not choices:
            raise RuntimeError("千问返回无 text 且无 choices，请检查模型与 API（可尝试 .env 中 CHAT_MODEL=qwen-turbo）")
        msg = getattr(choices[0], "message", None)
        if msg is not None:
            answer = getattr(msg, "content", None) or ""
    return answer, _sources_from_docs(docs)


def _sources_from_docs(docs):
    return [
        {"path": d.metadata.get("source", ""), "snippet": d.page_content[:200] + "..." if len(d.page_content) > 200 else d.page_content}
        for d in docs
    ]


def ask_stream(question: str, collection_name: str = "default", top_k: int | None = None, chat_model: str | None = None):
    """
    流式 RAG 问答。yield {"delta": ...} 与 {"sources": ...}，与现有格式一致。
    chat_model 为 None 或 qwen 系列用千问；为 gemini 系列用 Gemini。
    """
    settings = get_settings()
    effective_model = (chat_model or "").strip() or settings.DEFAULT_CHAT_MODEL

    docs = similarity_search(collection_name, question, k=top_k)
    if not docs:
        yield {"delta": "当前知识库暂无相关内容，无法基于已有资料回答。请先接入文档。"}
        yield {"sources": []}
        return

    messages = _build_messages(question, docs)

    if _is_gemini(effective_model):
        for event in gemini_service.chat_stream(messages, model=effective_model):
            yield event
        yield {"sources": _sources_from_docs(docs)}
        return
    # 千问
    if not settings.DASHSCOPE_API_KEY:
        raise ValueError("DASHSCOPE_API_KEY 未配置")
    dashscope.api_key = settings.DASHSCOPE_API_KEY
    stream = Generation.call(
        model=settings.CHAT_MODEL,
        messages=messages,
        stream=True,
    )
    for rsp in stream:
        if getattr(rsp, "status_code", 0) != 200:
            raise RuntimeError(f"千问调用失败: {getattr(rsp, 'code', '')} {getattr(rsp, 'message', '')}")
        output = getattr(rsp, "output", None)
        if not output:
            continue
        text = getattr(output, "text", None) or ""
        if not text and getattr(output, "choices", None):
            choices = output.choices
            if choices:
                msg = getattr(choices[0], "message", None)
                if msg is not None:
                    text = getattr(msg, "content", None) or ""
        if text:
            yield {"delta": text}
    yield {"sources": _sources_from_docs(docs)}
