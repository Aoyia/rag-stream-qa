"""文档加载：本地目录扫描与单文件，支持 PDF / MD / TXT。"""

from pathlib import Path

from langchain_community.document_loaders import (
    DirectoryLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_core.documents import Document

# Markdown 用 TextLoader 按 UTF-8 读
def _md_loader(path: str):
    return TextLoader(path, encoding="utf-8")


def load_from_directory(dir_path: str) -> list[Document]:
    """加载目录下的 PDF、MD、TXT，返回 Document 列表。"""
    path = Path(dir_path).resolve()
    if not path.is_dir():
        return []

    docs: list[Document] = []
    # PDF
    for f in path.glob("**/*.pdf"):
        try:
            loader = PyPDFLoader(str(f))
            docs.extend(loader.load())
        except Exception:
            continue
    # MD / TXT
    for ext in ("**/*.md", "**/*.txt"):
        for f in path.glob(ext):
            try:
                loader = _md_loader(str(f))
                docs.extend(loader.load())
            except Exception:
                continue

    # 为每个 doc 补全 source
    for d in docs:
        if not d.metadata.get("source"):
            d.metadata["source"] = str(path)
    return docs


def load_single_file(file_path: str) -> list[Document]:
    """单文件加载。"""
    p = Path(file_path)
    if not p.is_file():
        return []
    suffix = p.suffix.lower()
    if suffix == ".pdf":
        loader = PyPDFLoader(str(p))
        return loader.load()
    if suffix in (".md", ".txt"):
        loader = _md_loader(str(p))
        return loader.load()
    return []
