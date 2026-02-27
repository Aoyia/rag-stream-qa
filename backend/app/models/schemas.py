from pydantic import BaseModel, Field


class IngestBody(BaseModel):
    """本地目录接入：传入相对或绝对路径。"""

    path: str = Field(..., description="本地目录路径")
    collection_name: str = Field(default="default", description="知识库/集合名")


class IngestFileResponse(BaseModel):
    """单文件接入结果。"""

    filename: str
    chunks: int
    collection_name: str


class AskBody(BaseModel):
    """问答请求。"""

    question: str = Field(..., min_length=1)
    collection_name: str = Field(default="default")
    top_k: int | None = Field(default=None, description="覆盖默认检索条数")


class AskResponse(BaseModel):
    """问答响应。"""

    answer: str
    sources: list[dict] = Field(default_factory=list)  # [{ "path": "", "snippet": "" }]


class CollectionItem(BaseModel):
    name: str
    count: int


class CollectionsResponse(BaseModel):
    collections: list[CollectionItem]
