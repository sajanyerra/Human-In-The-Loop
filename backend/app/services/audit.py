import sqlite3

from app.database import get_db


def record_event(
    approval_id: str,
    event_type: str,
    actor: str = "system",
    detail: str | None = None,
    metadata: str = "{}",
    conn: sqlite3.Connection | None = None,
):
    if conn is not None:
        conn.execute(
            "INSERT INTO audit_events (approval_id, event_type, actor, detail, metadata_json) VALUES (?, ?, ?, ?, ?)",
            (approval_id, event_type, actor, detail, metadata),
        )
        return

    conn = get_db()
    conn.execute(
        "INSERT INTO audit_events (approval_id, event_type, actor, detail, metadata_json) VALUES (?, ?, ?, ?, ?)",
        (approval_id, event_type, actor, detail, metadata),
    )
    conn.commit()
    conn.close()
