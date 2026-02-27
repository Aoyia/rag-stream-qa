"""知识库列表。"""

from fastapi import APIRouter

from app.models import CollectionItem, CollectionsResponse
from app.services.store import list_collections

router = APIRouter(prefix="/api", tags=["collections"])


@router.get("/collections", response_model=CollectionsResponse)
def api_list_collections():
    """列出所有知识库（collection）及文档条数。"""
    items = [CollectionItem(name=name, count=count) for name, count in list_collections()]
    return CollectionsResponse(collections=items)
