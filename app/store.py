import json
import os
import sqlite3
from contextlib import closing

DB_PATH = "data/socialdesk.db"

def _conn():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS drafts ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "text TEXT NOT NULL, hashtags TEXT NOT NULL, "
        "status TEXT NOT NULL DEFAULT 'pendiente', "
        "reviewer_note TEXT)"
    )
    return conn

def _to_dict(row):
    return {
        "id": row["id"],
        "text": row["text"],
        "hashtags": json.loads(row["hashtags"]),
        "status": row["status"],
        "reviewer_note": row["reviewer_note"],
    }

def create_draft(text, hashtags):
    with closing(_conn()) as conn:
        cur = conn.execute(
            "INSERT INTO drafts (text, hashtags) VALUES (?, ?)",
            (text, json.dumps(hashtags)),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM drafts WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _to_dict(row)

def get_draft(draft_id):
    with closing(_conn()) as conn:
        row = conn.execute("SELECT * FROM drafts WHERE id = ?", (draft_id,)).fetchone()
        return _to_dict(row) if row else None

def set_status(draft_id, new_status, note=None):
    with closing(_conn()) as conn:
        cur = conn.execute(
            "UPDATE drafts SET status = ?, reviewer_note = ? "
            "WHERE id = ? AND status = 'pendiente'",
            (new_status, note, draft_id),
        )
        conn.commit()
        return cur.rowcount == 1
    