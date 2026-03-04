"""RAG 问答接口。"""

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.models import AskBody, AskResponse
from app.services.rag import ask, ask_stream

router = APIRouter(prefix="/api", tags=["chat"])


def _sse_message(obj: dict) -> bytes:
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n".encode("utf-8")


@router.post("/ask", response_model=AskResponse)
def api_ask(body: AskBody):
    """基于知识库的问答（非流式）。"""
    try:
        answer, sources = ask(
            question=body.question,
            collection_name=body.collection_name,
            top_k=body.top_k,
            chat_model=body.chat_model,
        )
        return AskResponse(answer=answer, sources=sources)
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"对话模型调用异常: {e!s}")


@router.post("/ask/stream")
def api_ask_stream(body: AskBody):
    """基于知识库的流式问答，返回 SSE。"""
    def gen():
        try:
            for event in ask_stream(
                question=body.question,
                collection_name=body.collection_name,
                top_k=body.top_k,
                chat_model=body.chat_model,
            ):
                yield _sse_message(event)
        except Exception as e:
            yield _sse_message({"error": str(e)})

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
