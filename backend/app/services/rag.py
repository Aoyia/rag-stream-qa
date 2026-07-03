"""RAG 问答：检索并调用大模型生成回答。"""

from app.config import get_settings
from app.services.store import similarity_search
from app.services import history
from app.services.llm.factory import LLMFactory

SYSTEM_PROMPT = """你是一个基于知识库的问答助手。请严格根据下面提供的「参考内容」回答用户问题。

【核心规则】
1. 回答的观点和事实必须完全基于提供的「参考内容」，不要编造或掺杂外部知识。
2. 如果参考内容中没有相关信息，请明确说「根据当前知识库无法回答」。
3. 必须在回答的句末或段落末尾，使用对应文献的编号进行行内引用标注，格式为 [1]、[2] 等。例如：“FastAPI 是一个现代的高性能 Web 框架[1]。”
4. 回答请简洁、准确，排版清晰。"""


def _build_messages(question: str, context_docs: list) -> list[dict]:
    """构建单轮问答的 messages。"""
    context_parts = []
    for idx, doc in enumerate(context_docs, 1):
        source_name = doc.metadata.get("source", "")
        file_name = source_name.split("/")[-1] if "/" in source_name else source_name
        context_parts.append(f"【文献 {idx}】(来源: {file_name})\n{doc.page_content}")
    context = "\n\n---\n\n".join(context_parts)
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"【参考内容】\n{context}\n\n【用户问题】\n{question}"},
    ]


def _build_messages_with_history(
    question: str,
    context_docs: list,
    history_messages: list[dict],
) -> list[dict]:
    """构建带历史对话的 messages。

    时序优化：
    1. System Prompt（系统背景）
    2. 历史会话内容（按照纯净的历史时间线正序追加）
    3. 将当前的“参考内容”与“用户问题”打包放入最后一条 User 消息
    """
    context_parts = []
    for idx, doc in enumerate(context_docs, 1):
        source_name = doc.metadata.get("source", "")
        file_name = source_name.split("/")[-1] if "/" in source_name else source_name
        context_parts.append(f"【文献 {idx}】(来源: {file_name})\n{doc.page_content}")
    context = "\n\n---\n\n".join(context_parts)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ]

    # 追加历史会话内容
    if history_messages:
        messages.extend(history_messages)

    # 在最末尾紧跟当前最新的参考内容与提问，保证高遵循度并保持时序纯净
    messages.append({
        "role": "user",
        "content": f"【参考内容】\n{context}\n\n【用户问题】\n{question}\n\n请严格基于上述参考内容回答我的问题。",
    })

    return messages


def ask(
    question: str,
    collection_name: str = "default",
    top_k: int | None = None,
    chat_model: str | None = None,
    conversation_id: str | None = None,
) -> tuple[str, list[dict]]:
    """
    执行 RAG 问答。返回 (answer, sources)。
    """
    settings = get_settings()
    effective_model = (chat_model or "").strip() or settings.CHAT_MODEL or settings.DEFAULT_CHAT_MODEL

    docs = similarity_search(collection_name, question, k=top_k)
    if not docs:
        return "当前知识库暂无相关内容，无法基于已有资料回答。请先接入文档。", []

    # 构建 messages
    if conversation_id:
        # 多轮对话：加载历史消息
        history_messages = history.get_messages_for_llm(
            conversation_id,
            window_size=settings.HISTORY_WINDOW_SIZE,
        )
        messages = _build_messages_with_history(question, docs, history_messages)
    else:
        # 单轮问答
        messages = _build_messages(question, docs)

    # 通过 LLMFactory 动态生产大模型服务进行对话
    llm = LLMFactory.get_llm(chat_model=effective_model)
    answer = llm.chat(messages, stream=False)
    
    return answer, _sources_from_docs(docs)


def _sources_from_docs(docs):
    return [
        {"path": d.metadata.get("source", ""), "snippet": d.page_content[:200] + "..." if len(d.page_content) > 200 else d.page_content}
        for d in docs
    ]


def ask_stream(
    question: str,
    collection_name: str = "default",
    top_k: int | None = None,
    chat_model: str | None = None,
    conversation_id: str | None = None,
):
    """
    流式 RAG 问答。yield {"delta": ...} 与 {"sources": ...}。
    """
    settings = get_settings()
    effective_model = (chat_model or "").strip() or settings.CHAT_MODEL or settings.DEFAULT_CHAT_MODEL

    docs = similarity_search(collection_name, question, k=top_k)
    if not docs:
        yield {"delta": "当前知识库暂无相关内容，无法基于已有资料回答。请先接入文档。"}
        yield {"sources": []}
        return

    # 构建 messages
    if conversation_id:
        # 多轮对话：加载历史消息
        history_messages = history.get_messages_for_llm(
            conversation_id,
            window_size=settings.HISTORY_WINDOW_SIZE,
        )
        messages = _build_messages_with_history(question, docs, history_messages)
    else:
        # 单轮问答
        messages = _build_messages(question, docs)

    # 通过 LLMFactory 动态生成流式对话
    llm = LLMFactory.get_llm(chat_model=effective_model)
    response_stream = llm.chat(messages, stream=True)
    
    for event in response_stream:
        yield event
        
    yield {"sources": _sources_from_docs(docs)}
