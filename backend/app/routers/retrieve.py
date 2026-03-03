"""仅检索接口：不调用 LLM，只返回向量检索结果，供评估与调试。"""

from fastapi import APIRouter

from app.config import get_settings
from app.models import RetrieveBody, RetrieveDocument, RetrieveResponse
from app.services import store

router = APIRouter(prefix="/api", tags=["retrieve"])


@router.post("/retrieve", response_model=RetrieveResponse)
def api_retrieve(body: RetrieveBody):
    """仅检索：根据问题在知识库中查最相关的若干段，不生成回答。"""
    top_k = body.top_k or get_settings().RETRIEVAL_TOP_K
    try:
        pairs = store.similarity_search_with_scores(
            collection_name=body.collection_name,
            query=body.question,
            k=top_k,
        )
    except AttributeError:
        docs = store.similarity_search(
            collection_name=body.collection_name,
            query=body.question,
            k=top_k,
        )
        pairs = [(d, None) for d in docs]

    documents = [
        RetrieveDocument(
            content=doc.page_content,
            metadata=doc.metadata or {},
            score=float(score) if score is not None else None,
        )
        for doc, score in pairs
    ]
    return RetrieveResponse(
        query=body.question,
        collection_name=body.collection_name,
        top_k=top_k,
        documents=documents,
    )
