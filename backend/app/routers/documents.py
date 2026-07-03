"""文档管理接口。"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.services.store import list_documents, delete_document

router = APIRouter(prefix="/api/documents", tags=["documents"])


class DeleteDocumentRequest(BaseModel):
    """删除文档请求。"""

    collection_name: str = Field(default="default", description="知识库名称")
    source: str = Field(..., description="文档路径（source）")


class DocumentItem(BaseModel):
    """文档项。"""

    source: str
    chunk_count: int


class DocumentListResponse(BaseModel):
    """文档列表响应。"""

    collection_name: str
    documents: list[DocumentItem]
    total: int


class DeleteDocumentResponse(BaseModel):
    """删除文档响应。"""

    success: bool
    collection_name: str
    source: str
    deleted_chunks: int


@router.get("", response_model=DocumentListResponse)
def get_documents(
    collection_name: str = Query(default="default", description="知识库名称"),
):
    """获取指定知识库下的文档列表。"""
    try:
        docs = list_documents(collection_name)
        return DocumentListResponse(
            collection_name=collection_name,
            documents=docs,
            total=len(docs),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文档列表失败: {e!s}")


@router.delete("", response_model=DeleteDocumentResponse)
def delete_doc(body: DeleteDocumentRequest):
    """从知识库中删除单个文档。"""
    try:
        deleted = delete_document(body.collection_name, body.source)
        if deleted == 0:
            raise HTTPException(status_code=404, detail="文档不存在")
        return DeleteDocumentResponse(
            success=True,
            collection_name=body.collection_name,
            source=body.source,
            deleted_chunks=deleted,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除文档失败: {e!s}")
