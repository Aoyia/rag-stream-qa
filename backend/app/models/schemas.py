from pydantic import BaseModel, Field


class IngestBody(BaseModel):
    """本地目录接入：传入相对或绝对路径。"""

    path: str = Field(..., description="本地目录路径")
    collection_name: str = Field(default="default", description="知识库/集合名")
    chunk_size: int | None = Field(default=None, description="分块大小，不传则用全局默认")
    chunk_overlap: int | None = Field(default=None, description="分块重叠，不传则用全局默认")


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
    chat_model: str | None = Field(default=None, description="对话模型，如 qwen-plus、gemini-1.5-flash；不传则用默认千问")


class AskResponse(BaseModel):
    """问答响应。"""

    answer: str
    sources: list[dict] = Field(default_factory=list)  # [{ "path": "", "snippet": "" }]


class CollectionItem(BaseModel):
    name: str
    count: int


class CollectionsResponse(BaseModel):
    collections: list[CollectionItem]


class RetrieveBody(BaseModel):
    """仅检索请求：不调用 LLM。"""

    question: str = Field(..., min_length=1)
    collection_name: str = Field(default="default")
    top_k: int | None = Field(default=None, description="检索条数")


class RetrieveDocument(BaseModel):
    """单条检索结果。"""

    content: str
    metadata: dict = Field(default_factory=dict)
    score: float | None = Field(default=None, description="相似度分数，若有")


class RetrieveResponse(BaseModel):
    """仅检索响应。"""

    query: str
    collection_name: str
    top_k: int
    documents: list[RetrieveDocument] = Field(default_factory=list)


# ---------- 评估 ----------


class EvalCase(BaseModel):
    """单条评估用例。"""

    id: str = Field(..., description="唯一标识")
    question: str = Field(..., description="标准问题")
    expected_sources: list[str] = Field(default_factory=list, description="期望命中的文档（文件名/basename）")
    expected_points: list[str] = Field(default_factory=list, description="期望答案中出现的要点")
    collection_name: str | None = Field(default=None, description="指定知识库，缺省用 default")
    remark: str | None = Field(default=None)


class EvalSet(BaseModel):
    """评估集：用例列表 + 元信息。"""

    name: str = Field(..., description="评估集名称")
    version: str = Field(default="1")
    description: str | None = None
    cases: list[EvalCase] = Field(default_factory=list)


class EvalRunRequest(BaseModel):
    """执行评估请求。"""

    set_name: str = Field(..., description="评估集文件名（不含路径），如 lowcode-v1")
    top_k: int | None = Field(default=None)
    collection_name: str | None = Field(default=None, description="覆盖用例中的知识库")


class EvalRunDetail(BaseModel):
    """单条用例的评估明细。"""

    case_id: str
    question: str
    retrieval_hit: bool = Field(description="检索是否命中期望来源")
    retrieval_rank: int | None = Field(default=None, description="第一个命中来源的排名 1-based，未命中为 None")
    answer_pass: bool = Field(description="答案是否包含至少一个期望要点")
    hit_points: list[str] = Field(default_factory=list, description="命中的期望要点")
    error: str | None = Field(default=None, description="该用例执行出错时的错误信息")


class EvalRunResponse(BaseModel):
    """评估运行结果。"""

    set_name: str
    total_cases: int
    summary: dict = Field(description="hit_at_k_rate, mrr, point_pass_rate")
    details: list[EvalRunDetail] = Field(default_factory=list)


# ---------- 会话管理 ----------


class ConversationCreate(BaseModel):
    """创建会话请求。"""

    title: str = Field(default="新对话", description="会话标题")
    collection_name: str = Field(default="default", description="关联知识库")


class Conversation(BaseModel):
    """会话信息。"""

    id: str
    title: str
    collection_name: str
    message_count: int = Field(default=0, description="消息数量")
    created_at: str
    updated_at: str


class ConversationListResponse(BaseModel):
    """会话列表响应。"""

    conversations: list[Conversation]
    total: int


class Message(BaseModel):
    """消息信息。"""

    id: str
    role: str = Field(description="user / assistant")
    content: str
    sources: list[dict] = Field(default_factory=list, description="参考来源（仅 assistant 有）")
    created_at: str


class ConversationDetailResponse(BaseModel):
    """会话详情响应。"""

    id: str
    title: str
    collection_name: str
    created_at: str
    updated_at: str
    messages: list[Message] = Field(default_factory=list)


class ConversationMessageRequest(BaseModel):
    """向会话追加消息（多轮问答）请求。"""

    question: str = Field(..., min_length=1, description="用户问题")
    top_k: int | None = Field(default=None, description="检索条数")
    chat_model: str | None = Field(default=None, description="对话模型")
    stream: bool = Field(default=False, description="是否流式输出")


class ConversationMessageResponse(BaseModel):
    """会话消息响应。"""

    message: Message
    conversation_id: str


class DeleteResponse(BaseModel):
    """通用删除响应。"""

    success: bool
    message: str
