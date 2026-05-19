import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "hitl.db"


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS approvals (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            payload TEXT NOT NULL DEFAULT '{}',
            status TEXT NOT NULL DEFAULT 'pending',
            callback_url TEXT,
            decided_by TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            decided_at TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            approval_id TEXT NOT NULL,
            action TEXT NOT NULL,
            detail TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (approval_id) REFERENCES approvals(id)
        )
    """)
    cursor.execute("PRAGMA table_info(approvals)")
    columns = [c[1] for c in cursor.fetchall()]
    if "decided_by" not in columns:
        cursor.execute("ALTER TABLE approvals ADD COLUMN decided_by TEXT")
    conn.commit()
    conn.close()
