import sqlite3
import os
from datetime import datetime, date

DB = "attendance.db"

# ─────────────────────────────────────────────
#  DB INIT
# ─────────────────────────────────────────────

def init_db():
    con = sqlite3.connect(DB)
    con.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT    NOT NULL,
            timestamp TEXT    NOT NULL,
            date      TEXT    NOT NULL,
            status    TEXT    NOT NULL DEFAULT 'present'
        )
    """)
    con.commit()
    con.close()


# ─────────────────────────────────────────────
#  MARK ATTENDANCE
# ─────────────────────────────────────────────

def mark_attendance(name, status="present", timestamp=None, day=None):
    """
    Inserts one attendance record.
    status can be: 'present' | 'late' | 'absent'
    """
    if not timestamp or not day:
        now = datetime.now()
        timestamp = timestamp or now.strftime("%Y-%m-%d %H:%M:%S")
        day = day or now.strftime("%Y-%m-%d")

    con = sqlite3.connect(DB)
    con.execute(
        "INSERT INTO attendance(name, timestamp, date, status) VALUES(?,?,?,?)",
        (name, timestamp, day, status)
    )
    con.commit()
    con.close()

    return {"name": name, "timestamp": timestamp, "date": day, "status": status}


# ─────────────────────────────────────────────
#  GET ATTENDANCE  (with optional filters)
# ─────────────────────────────────────────────

def get_attendance(filter_date=None, filter_name=None):
    """
    Returns attendance records.
    filter_date : 'YYYY-MM-DD'  — only that day
    filter_name : str           — only that person
    """
    con = sqlite3.connect(DB)

    query  = "SELECT id, name, timestamp, date, status FROM attendance WHERE 1=1"
    params = []

    if filter_date:
        query  += " AND date = ?"
        params.append(filter_date)

    if filter_name:
        query  += " AND name LIKE ?"
        params.append(f"%{filter_name}%")

    query += " ORDER BY timestamp DESC"

    rows = con.execute(query, params).fetchall()
    con.close()

    return [
        {"id": r[0], "name": r[1], "timestamp": r[2], "date": r[3], "status": r[4]}
        for r in rows
    ]


# ─────────────────────────────────────────────
#  GET TODAY'S ATTENDANCE
# ─────────────────────────────────────────────

def get_today():
    today = date.today().strftime("%Y-%m-%d")
    return get_attendance(filter_date=today)


# ─────────────────────────────────────────────
#  CHECK DUPLICATE  (already marked today?)
# ─────────────────────────────────────────────

def already_marked_today(name):
    """Returns True if this person already has a record today."""
    today = date.today().strftime("%Y-%m-%d")
    con   = sqlite3.connect(DB)
    count = con.execute(
        "SELECT COUNT(*) FROM attendance WHERE name=? AND date=?",
        (name, today)
    ).fetchone()[0]
    con.close()
    return count > 0


# ─────────────────────────────────────────────
#  DELETE A RECORD BY ID
# ─────────────────────────────────────────────

def delete_record(record_id):
    con = sqlite3.connect(DB)
    cur = con.execute("DELETE FROM attendance WHERE id=?", (record_id,))
    con.commit()
    con.close()

    if cur.rowcount == 0:
        return {"status": "error", "msg": f"No record with id={record_id}"}
    return {"status": "success", "msg": f"Record {record_id} deleted"}


# ─────────────────────────────────────────────
#  CLEAR TODAY'S ATTENDANCE
# ─────────────────────────────────────────────

def clear_today():
    today = date.today().strftime("%Y-%m-%d")
    con   = sqlite3.connect(DB)
    cur   = con.execute("DELETE FROM attendance WHERE date=?", (today,))
    con.commit()
    con.close()
    return {"status": "success", "msg": f"Cleared {cur.rowcount} records for {today}"}


# ─────────────────────────────────────────────
#  STATS  (summary per person)
# ─────────────────────────────────────────────

def get_stats():
    """Returns per-person total count and last seen timestamp."""
    con  = sqlite3.connect(DB)
    rows = con.execute("""
        SELECT name,
               COUNT(*)      AS total,
               MAX(timestamp) AS last_seen
        FROM attendance
        GROUP BY name
        ORDER BY total DESC
    """).fetchall()
    con.close()

    return [{"name": r[0], "total": r[1], "last_seen": r[2]} for r in rows]

def is_duplicate(name, timestamp):
    """Checks if a record with same name and exact timestamp exists."""
    con = sqlite3.connect(DB)
    count = con.execute(
        "SELECT COUNT(*) FROM attendance WHERE name=? AND timestamp=?",
        (name, timestamp)
    ).fetchone()[0]
    con.close()
    return count > 0