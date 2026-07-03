from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings, ensure_dirs
from app.routers import chat, collections, conversations, documents, ingest, retrieve, eval


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_dirs(get_settings())
    yield


app = FastAPI(
    title="RAG 知识库 API",
    description="企业级 RAG 知识库：接入、检索、问答",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingest.router)
app.include_router(chat.router)
app.include_router(retrieve.router)
app.include_router(eval.router)
app.include_router(collections.router)
app.include_router(conversations.router)
app.include_router(documents.router)


@app.get("/")
def root():
    return {"message": "RAG 知识库 API", "docs": "/docs"}
