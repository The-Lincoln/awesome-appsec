import sqlite3
import json
from datetime import datetime
from pathlib import Path
from agent.config import DB_PATH


def get_connection():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS resources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            url TEXT NOT NULL,
            remark TEXT,
            resource_date TEXT,
            free INTEGER DEFAULT 1,
            category TEXT NOT NULL,
            resource_type TEXT NOT NULL,
            detected_at TEXT NOT NULL,
            processed INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resource_id INTEGER NOT NULL,
            platform TEXT NOT NULL,
            content TEXT NOT NULL,
            thread_content TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            platform_post_id TEXT,
            scheduled_at TEXT,
            posted_at TEXT,
            error_message TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (resource_id) REFERENCES resources(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def insert_resource(file_path, name, url, remark, resource_date, free, category, resource_type):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat()
    try:
        cursor.execute("""
            INSERT INTO resources (file_path, name, url, remark, resource_date, free, category, resource_type, detected_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (file_path, name, url, remark or "", resource_date or "", 1 if free else 0, category, resource_type, now))
        conn.commit()
        resource_id = cursor.lastrowid
        return resource_id
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_resource_by_path(file_path):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM resources WHERE file_path = ?", (file_path,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_resources(limit=50, offset=0):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM resources ORDER BY detected_at DESC LIMIT ? OFFSET ?",
        (limit, offset)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_unprocessed_resources():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM resources WHERE processed = 0 ORDER BY detected_at ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_resource_processed(resource_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE resources SET processed = 1 WHERE id = ?", (resource_id,))
    conn.commit()
    conn.close()


def insert_post(resource_id, platform, content, thread_content=None, scheduled_at=None):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat()
    thread_json = json.dumps(thread_content) if thread_content else None
    cursor.execute("""
        INSERT INTO posts (resource_id, platform, content, thread_content, status, scheduled_at, created_at)
        VALUES (?, ?, ?, ?, 'pending', ?, ?)
    """, (resource_id, platform, content, thread_json, scheduled_at, now))
    conn.commit()
    post_id = cursor.lastrowid
    conn.close()
    return post_id


def get_all_posts(limit=50, offset=0):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.*, r.name as resource_name, r.category, r.resource_type
        FROM posts p
        JOIN resources r ON p.resource_id = r.id
        ORDER BY p.created_at DESC
        LIMIT ? OFFSET ?
    """, (limit, offset))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_pending_posts():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.*, r.name as resource_name, r.url, r.remark, r.category, r.resource_type
        FROM posts p
        JOIN resources r ON p.resource_id = r.id
        WHERE p.status = 'pending'
        ORDER BY p.created_at ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_post_status(post_id, status, platform_post_id=None, error_message=None):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat()
    posted_at = now if status == "posted" else None
    cursor.execute("""
        UPDATE posts SET status = ?, platform_post_id = ?, error_message = ?, posted_at = ?
        WHERE id = ?
    """, (status, platform_post_id, error_message, posted_at, post_id))
    conn.commit()
    conn.close()


def get_setting(key, default=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key, value):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat()
    cursor.execute("""
        INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
    """, (key, value, now))
    conn.commit()
    conn.close()


def get_stats():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as total FROM resources")
    total_resources = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) as total FROM resources WHERE processed = 0")
    pending_resources = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) as total FROM posts WHERE status = 'posted'")
    total_posted = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) as total FROM posts WHERE status = 'pending'")
    total_pending_posts = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) as total FROM posts WHERE status = 'failed'")
    total_failed = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT platform, COUNT(*) as count
        FROM posts WHERE status = 'posted'
        GROUP BY platform
    """)
    by_platform = {row["platform"]: row["count"] for row in cursor.fetchall()}

    conn.close()
    return {
        "total_resources": total_resources,
        "pending_resources": pending_resources,
        "total_posted": total_posted,
        "total_pending_posts": total_pending_posts,
        "total_failed": total_failed,
        "by_platform": by_platform,
    }
