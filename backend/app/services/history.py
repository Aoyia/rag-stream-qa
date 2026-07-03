"""会话历史记录服务（SQLite 存储）。"""

import sqlite3
import uuid
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.config import get_settings


def _get_db_path() -> str:
    """获取数据库文件路径。"""
    settings = get_settings()
    db_path = Path(settings.HISTORY_DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return str(db_path)


def _get_conn() -> sqlite3.Connection:
    """获取数据库连接。"""
    conn = sqlite3.connect(_get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """初始化数据库表结构。"""
    conn = _get_conn()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                collection_name TEXT NOT NULL DEFAULT 'default',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                sources TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_messages_conversation_id
                ON messages(conversation_id);
            CREATE INDEX IF NOT EXISTS idx_messages_created_at
                ON messages(created_at);
            """
        )
        conn.commit()
    finally:
        conn.close()


def _now_iso() -> str:
    """获取当前时间 ISO 格式字符串。"""
    return datetime.now(timezone.utc).isoformat()


# ---------- 会话管理 ----------


def create_conversation(title: str = "新对话", collection_name: str = "default") -> dict:
    """创建新会话。"""
    conn = _get_conn()
    try:
        conv_id = f"conv_{uuid.uuid4().hex[:12]}"
        now = _now_iso()
        conn.execute(
            "INSERT INTO conversations (id, title, collection_name, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (conv_id, title, collection_name, now, now),
        )
        conn.commit()
        return {
            "id": conv_id,
            "title": title,
            "collection_name": collection_name,
            "message_count": 0,
            "created_at": now,
            "updated_at": now,
        }
    finally:
        conn.close()


def list_conversations(limit: int = 50, offset: int = 0) -> tuple[list[dict], int]:
    """获取会话列表，按更新时间倒序。"""
    conn = _get_conn()
    try:
        # 总数
        total_row = conn.execute("SELECT COUNT(*) as cnt FROM conversations").fetchone()
        total = total_row["cnt"] if total_row else 0

        # 列表 + 消息数量
        rows = conn.execute(
            """
            SELECT c.*, COUNT(m.id) as message_count
            FROM conversations c
            LEFT JOIN messages m ON c.id = m.conversation_id
            GROUP BY c.id
            ORDER BY c.updated_at DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()

        conversations = []
        for row in rows:
            conversations.append(
                {
                    "id": row["id"],
                    "title": row["title"],
                    "collection_name": row["collection_name"],
                    "message_count": row["message_count"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                }
            )
        return conversations, total
    finally:
        conn.close()


def get_conversation(conversation_id: str) -> Optional[dict]:
    """获取会话详情（不含消息）。"""
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "title": row["title"],
            "collection_name": row["collection_name"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
    finally:
        conn.close()


def get_conversation_with_messages(conversation_id: str) -> Optional[dict]:
    """获取会话详情（含所有消息）。"""
    conn = _get_conn()
    try:
        conv_row = conn.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
        if not conv_row:
            return None

        msg_rows = conn.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conversation_id,),
        ).fetchall()

        messages = []
        for row in msg_rows:
            sources = []
            if row["sources"]:
                try:
                    sources = json.loads(row["sources"])
                except (json.JSONDecodeError, TypeError):
                    sources = []
            messages.append(
                {
                    "id": row["id"],
                    "role": row["role"],
                    "content": row["content"],
                    "sources": sources,
                    "created_at": row["created_at"],
                }
            )

        return {
            "id": conv_row["id"],
            "title": conv_row["title"],
            "collection_name": conv_row["collection_name"],
            "created_at": conv_row["created_at"],
            "updated_at": conv_row["updated_at"],
            "messages": messages,
        }
    finally:
        conn.close()


def delete_conversation(conversation_id: str) -> bool:
    """删除会话及其所有消息。"""
    conn = _get_conn()
    try:
        # 先删消息
        conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
        # 再删会话
        cursor = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def update_conversation_updated_at(conversation_id: str) -> None:
    """更新会话的更新时间。"""
    conn = _get_conn()
    try:
        conn.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (_now_iso(), conversation_id),
        )
        conn.commit()
    finally:
        conn.close()


# ---------- 消息管理 ----------


def add_message(
    conversation_id: str,
    role: str,
    content: str,
    sources: Optional[list[dict]] = None,
) -> dict:
    """向会话追加一条消息。"""
    conn = _get_conn()
    try:
        msg_id = f"msg_{uuid.uuid4().hex[:12]}"
        now = _now_iso()
        sources_json = json.dumps(sources, ensure_ascii=False) if sources else None

        conn.execute(
            "INSERT INTO messages (id, conversation_id, role, content, sources, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (msg_id, conversation_id, role, content, sources_json, now),
        )
        conn.commit()

        # 更新会话的更新时间
        update_conversation_updated_at(conversation_id)

        return {
            "id": msg_id,
            "role": role,
            "content": content,
            "sources": sources or [],
            "created_at": now,
        }
    finally:
        conn.close()


def get_messages(conversation_id: str, limit: Optional[int] = None) -> list[dict]:
    """获取会话的消息列表，按时间正序。

    Args:
        conversation_id: 会话 ID
        limit: 返回最近的 N 条消息，None 返回全部
    """
    conn = _get_conn()
    try:
        if limit is not None:
            # 取最近 N 条，然后反转成正序
            rows = conn.execute(
                """
                SELECT * FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (conversation_id, limit * 2),  # 多取一些，保证 user+assistant 成对
            ).fetchall()
            rows = list(reversed(rows))
        else:
            rows = conn.execute(
                """
                SELECT * FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at ASC
                """,
                (conversation_id,),
            ).fetchall()

        messages = []
        for row in rows:
            sources = []
            if row["sources"]:
                try:
                    sources = json.loads(row["sources"])
                except (json.JSONDecodeError, TypeError):
                    sources = []
            messages.append(
                    {
                        "id": row["id"],
                        "role": row["role"],
                        "content": row["content"],
                        "sources": sources,
                        "created_at": row["created_at"],
                    }
                )
        return messages
    finally:
        conn.close()


def get_messages_for_llm(conversation_id: str, window_size: int = 5) -> list[dict]:
    """获取用于 LLM 输入的历史消息（滑动窗口）。

    只保留 role 和 content 字段，取最近 window_size 轮对话。
    """
    messages = get_messages(conversation_id)
    # 过滤掉系统消息，只保留 user 和 assistant
    chat_messages = [
        {"role": m["role"], "content": m["content"]}
        for m in messages
        if m["role"] in ("user", "assistant")
    ]
    # 滑动窗口：保留最近 N 轮（N * 2 条消息）
    if len(chat_messages) > window_size * 2:
        chat_messages = chat_messages[-window_size * 2 :]
    return chat_messages


# 初始化数据库
init_db()
