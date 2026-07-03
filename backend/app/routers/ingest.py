"""文档接入：本地目录扫描、单文件上传。"""

import os
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from app.config import get_settings, ensure_dirs
from app.models import IngestBody, IngestFileResponse
from app.services.loader import load_from_directory, load_single_file
from app.services.store import add_documents

router = APIRouter(prefix="/api", tags=["ingest"])

# 项目根目录（backend 的上一级），用于解析相对路径如 sample-knowledge
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent


def _resolve_path(path_str: str) -> str:
    """相对路径解析为项目根下的绝对路径，已是绝对路径则直接返回。"""
    p = path_str.strip()
    if not p:
        return p
    if os.path.isabs(p):
        return p
    return str((PROJECT_ROOT / p).resolve())


@router.post("/ingest/path", response_model=dict)
def ingest_path(body: IngestBody):
    """按本地路径扫描目录并写入指定知识库。相对路径会基于项目根解析。"""
    try:
        ensure_dirs(get_settings())
        resolved = _resolve_path(body.path)
        docs = load_from_directory(resolved)
        if not docs:
            raise HTTPException(status_code=400, detail="目录下未发现支持的文档（PDF/MD/TXT）或路径无效")
        count = add_documents(body.collection_name, docs, chunk_size=body.chunk_size, chunk_overlap=body.chunk_overlap)
        return {"collection_name": body.collection_name, "documents": len(docs), "chunks": count}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ingest/upload", response_model=IngestFileResponse)
async def ingest_upload(
    file: UploadFile = File(...),
    collection_name: str = Form("default"),
    chunk_size: int | None = Form(default=None),
    chunk_overlap: int | None = Form(default=None),
):
    """上传单个文件并写入指定知识库。"""
    settings = get_settings()
    ensure_dirs(settings)
    path = None
    try:
        import os
        path = os.path.join(settings.UPLOAD_DIR, file.filename or "upload")
        with open(path, "wb") as f:
            f.write(await file.read())
        docs = load_single_file(path)
        if not docs:
            raise HTTPException(status_code=400, detail="不支持的文件类型或无法解析（仅支持 PDF/MD/TXT）")
        chunks = add_documents(collection_name, docs, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        return IngestFileResponse(filename=file.filename or "upload", chunks=chunks, collection_name=collection_name)
    finally:
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass
