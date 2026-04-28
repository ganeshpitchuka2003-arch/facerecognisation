import json, sqlite3, os

# ── Check old file exists
if not os.path.exists("attendance_log.json"):
    print("❌ attendance_log.json not found. Nothing to migrate.")
    exit()

# ── Load old data
old_data = json.load(open("attendance_log.json"))
print(f"Found {len(old_data)} old records...")

# ── Create / connect to new SQLite database
con = sqlite3.connect("attendance.db")
con.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        name      TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        date      TEXT NOT NULL,
        status    TEXT NOT NULL DEFAULT 'present'
    )
""")

# ── Copy each record across
count = 0
for entry in old_data:
    name      = entry.get("name", "").strip()
    timestamp = entry.get("timestamp", "").strip()

    if not name or not timestamp:
        print(f"  ⚠️  Skipping bad entry: {entry}")
        continue

    date = timestamp.split(" ")[0]   # extract YYYY-MM-DD from timestamp

    con.execute(
        "INSERT INTO attendance(name, timestamp, date, status) VALUES(?,?,?,?)",
        (name, timestamp, date, "present")
    )
    count += 1

con.commit()
con.close()

print(f"✅ Migration complete — {count} records saved to attendance.db")