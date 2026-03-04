"""知识库列表与重置。"""

from fastapi import APIRouter, HTTPException

from app.models import CollectionItem, CollectionsResponse
from app.services.store import list_collections, delete_collection

router = APIRouter(prefix="/api", tags=["collections"])


@router.get("/collections", response_model=CollectionsResponse)
def api_list_collections():
    """列出所有知识库（collection）及文档条数。"""
    items = [CollectionItem(name=name, count=count) for name, count in list_collections()]
    return CollectionsResponse(collections=items)


@router.delete("/collections/{collection_name}")
def api_delete_collection(collection_name: str):
    """重置/删除指定知识库，清空其所有数据。"""
    try:
        delete_collection(collection_name)
        return {"ok": True, "message": f"已重置知识库「{collection_name}」"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
