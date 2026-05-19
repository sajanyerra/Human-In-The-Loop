import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "hitl.db"


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='approvals'")
    existing = cursor.fetchone()

    if existing is not None:
        cursor.execute("PRAGMA table_info(approvals)")
        current_columns = {c[1] for c in cursor.fetchall()}
        is_v1 = "summary" in current_columns and "human_summary" not in current_columns
        if is_v1:
            if os.environ.get("HITL_RESET_DB") == "1":
                cursor.execute("DROP TABLE IF EXISTS audit_events")
                cursor.execute("DROP TABLE IF EXISTS approvals")
            else:
                conn.close()
                raise RuntimeError(
                    "v1 database detected but HITL_RESET_DB=1 is not set. "
                    "Set the env var to migrate, or delete hitl.db manually."
                )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS approvals (
            id                    TEXT PRIMARY KEY,
            title                 TEXT NOT NULL,
            human_summary         TEXT NOT NULL,
            recommended_action    TEXT NOT NULL DEFAULT 'review',
            risk_level            TEXT NOT NULL DEFAULT 'medium',
            source_system         TEXT NOT NULL DEFAULT '',
            external_workflow_id  TEXT NOT NULL DEFAULT '',
            status                TEXT NOT NULL DEFAULT 'pending',
            key_facts             TEXT NOT NULL DEFAULT '[]',
            raw_payload           TEXT NOT NULL DEFAULT '{}',
            callback_url          TEXT,
            callback_method       TEXT NOT NULL DEFAULT 'POST',
            callback_headers      TEXT NOT NULL DEFAULT '{}',
            preferred_channels    TEXT NOT NULL DEFAULT '["ui"]',
            reviewer_hint         TEXT,
            decided_by            TEXT,
            decision_comment      TEXT,
            created_at            TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at            TEXT NOT NULL DEFAULT (datetime('now')),
            decided_at            TEXT,
            expires_at            TEXT,
            auto_summarized       INTEGER NOT NULL DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_events (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            approval_id     TEXT NOT NULL,
            event_type      TEXT NOT NULL,
            actor           TEXT,
            detail          TEXT,
            metadata_json   TEXT NOT NULL DEFAULT '{}',
            created_at      TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (approval_id) REFERENCES approvals(id)
        )
    """)

    cursor.execute("PRAGMA table_info(approvals)")
    columns = {c[1] for c in cursor.fetchall()}
    if existing is not None and "auto_summarized" not in columns:
        cursor.execute("ALTER TABLE approvals ADD COLUMN auto_summarized INTEGER NOT NULL DEFAULT 0")

    conn.commit()
    conn.close()
