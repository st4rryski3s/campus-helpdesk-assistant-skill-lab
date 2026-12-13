"""
database/db_utils.py
---------------------
Central database utility module for the Campus Helpdesk Knowledge Assistant.

Responsibilities:
    - Establishing SQLite connections (with context managers)
    - Initializing the database and creating tables
    - CRUD operations for knowledge-base articles
    - Searching articles (basic SQL-level search, used by the Search page)
    - Saving and retrieving conversation history
    - Computing knowledge-base statistics
    - Checking database connection / health status

All SQL is parameterized. No string-formatted SQL is used anywhere in this
module, which prevents SQL injection and is good practice to mention during
a viva/presentation.
"""

from __future__ import annotations

import sqlite3
import json
import os
from contextlib import contextmanager
from datetime import datetime
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(DB_DIR, "data", "helpdesk.db")

VALID_CATEGORIES = [
    "Wi-Fi & Network",
    "LMS & Academics",
    "College Email",
    "Password & Account",
    "Examination Portal",
    "Browser Troubleshooting",
    "Laboratory Systems",
    "Software & Applications",
    "Other",
]


# ---------------------------------------------------------------------------
# Connection handling
# ---------------------------------------------------------------------------

@contextmanager
def get_connection():
    """
    Context-managed SQLite connection.

    Ensures the data/ directory exists, enables foreign key support and
    row-dict access, and guarantees the connection is closed even if an
    exception occurs inside the `with` block.
    """
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def check_connection_status() -> Dict[str, Any]:
    """Returns a small health-check dict used by the UI's status indicator."""
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
        size_kb = round(os.path.getsize(DB_PATH) / 1024, 2) if os.path.exists(DB_PATH) else 0
        return {"connected": True, "db_path": DB_PATH, "size_kb": size_kb}
    except Exception as e:
        return {"connected": False, "error": str(e)}


# ---------------------------------------------------------------------------
# Initialization
# ---------------------------------------------------------------------------

def initialize_database() -> None:
    """Creates the two mandatory tables if they do not already exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS articles (
                article_id INTEGER PRIMARY KEY AUTOINCREMENT,
                title      TEXT NOT NULL CHECK (length(trim(title)) > 0),
                category   TEXT NOT NULL,
                content    TEXT NOT NULL CHECK (length(trim(content)) > 0),
                keywords   TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                conversation_id       INTEGER PRIMARY KEY AUTOINCREMENT,
                user_question         TEXT NOT NULL,
                retrieved_article_ids TEXT NOT NULL,
                assistant_answer      TEXT NOT NULL,
                created_at            TEXT NOT NULL
            )
            """
        )
        # Helpful indexes for search performance (not mandatory, but good practice)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_articles_category ON articles(category)")


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def _validate_article_fields(title: str, category: str, content: str, keywords: str) -> Optional[str]:
    """Returns an error message string if invalid, else None."""
    if not title or not title.strip():
        return "Article title cannot be empty."
    if not content or not content.strip():
        return "Article content cannot be empty."
    if category not in VALID_CATEGORIES:
        return f"Category must be one of: {', '.join(VALID_CATEGORIES)}"
    if not keywords or not keywords.strip():
        return "Keywords cannot be empty (comma-separated list expected)."
    return None


# ---------------------------------------------------------------------------
# Article CRUD
# ---------------------------------------------------------------------------

def insert_article(title: str, category: str, content: str, keywords: str) -> Dict[str, Any]:
    error = _validate_article_fields(title, category, content, keywords)
    if error:
        return {"success": False, "error": error}

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO articles (title, category, content, keywords, updated_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (title.strip(), category, content.strip(), keywords.strip(), now),
        )
        return {"success": True, "article_id": cur.lastrowid}


def update_article(article_id: int, title: str, category: str, content: str, keywords: str) -> Dict[str, Any]:
    error = _validate_article_fields(title, category, content, keywords)
    if error:
        return {"success": False, "error": error}

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        cur = conn.execute(
            "UPDATE articles SET title=?, category=?, content=?, keywords=?, updated_at=? "
            "WHERE article_id=?",
            (title.strip(), category, content.strip(), keywords.strip(), now, article_id),
        )
        if cur.rowcount == 0:
            return {"success": False, "error": f"No article found with id {article_id}."}
        return {"success": True}


def delete_article(article_id: int) -> Dict[str, Any]:
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM articles WHERE article_id=?", (article_id,))
        if cur.rowcount == 0:
            return {"success": False, "error": f"No article found with id {article_id}."}
        return {"success": True}


def get_all_articles() -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM articles ORDER BY updated_at DESC").fetchall()
        return [dict(r) for r in rows]


def get_article_by_id(article_id: int) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM articles WHERE article_id=?", (article_id,)).fetchone()
        return dict(row) if row else None


def get_articles_by_ids(article_ids: List[int]) -> List[Dict[str, Any]]:
    """Fetch multiple articles by id, preserving the input order (relevance order)."""
    if not article_ids:
        return []
    with get_connection() as conn:
        placeholders = ",".join("?" for _ in article_ids)
        rows = conn.execute(
            f"SELECT * FROM articles WHERE article_id IN ({placeholders})", article_ids
        ).fetchall()
        by_id = {r["article_id"]: dict(r) for r in rows}
        return [by_id[i] for i in article_ids if i in by_id]


def search_articles_sql(query: str, category: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Basic case-insensitive SQL-level search across title, keywords and content.
    Used by the dedicated "Search Knowledge Base" page (Feature 2) — distinct
    from the smarter TF-IDF relevance engine used by the Assistant (Feature 3/4).
    """
    like = f"%{query.strip().lower()}%"
    sql = (
        "SELECT * FROM articles WHERE "
        "(LOWER(title) LIKE ? OR LOWER(keywords) LIKE ? OR LOWER(content) LIKE ?)"
    )
    params: List[Any] = [like, like, like]
    if category and category != "All Categories":
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY updated_at DESC"
    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def count_articles() -> int:
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) AS c FROM articles").fetchone()["c"]


# ---------------------------------------------------------------------------
# Conversations
# ---------------------------------------------------------------------------

def save_conversation(user_question: str, retrieved_article_ids: List[int], assistant_answer: str) -> int:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO conversations (user_question, retrieved_article_ids, assistant_answer, created_at) "
            "VALUES (?, ?, ?, ?)",
            (user_question.strip(), json.dumps(retrieved_article_ids), assistant_answer, now),
        )
        return cur.lastrowid


def get_all_conversations() -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM conversations ORDER BY created_at DESC"
        ).fetchall()
        results = []
        for r in rows:
            d = dict(r)
            try:
                d["retrieved_article_ids"] = json.loads(d["retrieved_article_ids"])
            except (json.JSONDecodeError, TypeError):
                d["retrieved_article_ids"] = []
            results.append(d)
        return results


def search_conversations(query: str) -> List[Dict[str, Any]]:
    all_convos = get_all_conversations()
    if not query or not query.strip():
        return all_convos
    q = query.strip().lower()
    return [c for c in all_convos if q in c["user_question"].lower() or q in c["assistant_answer"].lower()]


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------

def get_kb_statistics() -> Dict[str, Any]:
    with get_connection() as conn:
        total_articles = conn.execute("SELECT COUNT(*) AS c FROM articles").fetchone()["c"]
        total_conversations = conn.execute("SELECT COUNT(*) AS c FROM conversations").fetchone()["c"]

        by_category_rows = conn.execute(
            "SELECT category, COUNT(*) AS c FROM articles GROUP BY category ORDER BY c DESC"
        ).fetchall()
        by_category = {r["category"]: r["c"] for r in by_category_rows}

        unsupported = conn.execute(
            "SELECT COUNT(*) AS c FROM conversations WHERE retrieved_article_ids = '[]'"
        ).fetchone()["c"]

        last_updated_row = conn.execute(
            "SELECT MAX(updated_at) AS t FROM articles"
        ).fetchone()
        last_updated = last_updated_row["t"] if last_updated_row else None

        return {
            "total_articles": total_articles,
            "total_conversations": total_conversations,
            "articles_by_category": by_category,
            "unsupported_conversations": unsupported,
            "last_updated": last_updated,
        }
