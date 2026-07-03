"""会话管理接口。"""

import json

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.models.schemas import (
    ConversationCreate,
    ConversationListResponse,
    ConversationDetailResponse,
    ConversationMessageRequest,
    ConversationMessageResponse,
    DeleteResponse,
)
from app.services import history
from app.services.rag import ask, ask_stream

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


def _sse_message(obj: dict) -> bytes:
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n".encode("utf-8")


@router.post("", response_model=dict)
def create_conversation(body: ConversationCreate):
    """创建新会话。"""
    conv = history.create_conversation(
        title=body.title,
        collection_name=body.collection_name,
    )
    return conv


@router.get("", response_model=ConversationListResponse)
def list_conversations(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    """获取会话列表，按更新时间倒序。"""
    conversations, total = history.list_conversations(limit=limit, offset=offset)
    return ConversationListResponse(conversations=conversations, total=total)


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(conversation_id: str):
    """获取会话详情（含所有消息）。"""
    conv = history.get_conversation_with_messages(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="会话不存在")
    return ConversationDetailResponse(**conv)


@router.delete("/{conversation_id}", response_model=DeleteResponse)
def delete_conversation(conversation_id: str):
    """删除会话及其所有消息。"""
    success = history.delete_conversation(conversation_id)
    if not success:
        raise HTTPException(status_code=404, detail="会话不存在")
    return DeleteResponse(success=True, message="会话已删除")


@router.post("/{conversation_id}/messages")
def add_message(conversation_id: str, body: ConversationMessageRequest):
    """向会话追加消息（多轮问答）。

    - 非流式：返回完整回答
    - 流式：返回 SSE 流
    """
    # 检查会话是否存在
    conv = history.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="会话不存在")

    collection_name = conv["collection_name"]

    if body.stream:
        # 流式响应
        def gen():
            try:
                full_answer = ""
                sources = []
                for event in ask_stream(
                    question=body.question,
                    collection_name=collection_name,
                    top_k=body.top_k,
                    chat_model=body.chat_model,
                    conversation_id=conversation_id,
                ):
                    if "delta" in event:
                        full_answer += event["delta"]
                    if "sources" in event:
                        sources = event["sources"]
                    yield _sse_message(event)

                # 保存到历史记录
                history.add_message(conversation_id, "user", body.question)
                history.add_message(conversation_id, "assistant", full_answer, sources)

            except Exception as e:
                yield _sse_message({"error": str(e)})

        return StreamingResponse(
            gen(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    else:
        # 非流式响应
        try:
            answer, sources = ask(
                question=body.question,
                collection_name=collection_name,
                top_k=body.top_k,
                chat_model=body.chat_model,
                conversation_id=conversation_id,
            )

            # 保存到历史记录
            history.add_message(conversation_id, "user", body.question)
            msg = history.add_message(conversation_id, "assistant", answer, sources)

            return ConversationMessageResponse(
                message=msg,
                conversation_id=conversation_id,
            )
        except (ValueError, RuntimeError) as e:
            raise HTTPException(status_code=502, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"对话模型调用异常: {e!s}")
