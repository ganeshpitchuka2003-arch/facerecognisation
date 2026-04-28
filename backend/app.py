from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import numpy as np
import cv2
import base64
import csv
import io
import os

from face_engine import (
    register_face, recognize_face,
    list_people, delete_face, rename_face, clear_all_faces,
    load_encodings
)
from database import (
    init_db,
    mark_attendance, get_attendance, get_today,
    already_marked_today, delete_record, clear_today, get_stats
)

app = Flask(__name__)
CORS(app)

# Initialise the DB table once at startup (not on every request)
init_db()

PORT = int(os.environ.get("PORT", 5000))


# ─────────────────────────────────────────────
#  HELPER — decode base64 image → cv2 frame
# ─────────────────────────────────────────────

def decode_image(base64_str):
    try:
        if "," in base64_str:
            base64_str = base64_str.split(",")[1]
        img_data = base64.b64decode(base64_str)
        nparr = np.frombuffer(img_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        return frame
    except Exception as e:
        print(f"Error decoding image: {e}")
        return None


# ═════════════════════════════════════════════
#  CORE ATTENDANCE ROUTES
# ═════════════════════════════════════════════

@app.route("/register", methods=["POST"])
def register():
    data = request.json
    name = data.get("name")
    image_b64 = data.get("image")

    image = decode_image(image_b64)
    if image is None:
        return jsonify({"status": "error", "msg": "Invalid image"}), 400

    result = register_face(name, image)
    return jsonify(result)


@app.route("/recognize", methods=["POST"])
def recognize():
    data = request.json
    image_b64 = data.get("image")

    image = decode_image(image_b64)
    if image is None:
        return jsonify({"status": "error", "msg": "Invalid image"}), 400

    result = recognize_face(image)
    if result["status"] == "success":
        # Mark attendance automatically if recognized
        mark_attendance(result["name"])

    return jsonify(result)


@app.route("/mark_manual", methods=["POST"])
def mark_manual():
    data = request.json
    name = data.get("name")
    if not name:
        return jsonify({"status": "error", "msg": "Name is required"}), 400

    mark_attendance(name)
    return jsonify({"status": "success", "msg": f"Attendance marked for {name}"})


# ═════════════════════════════════════════════
#  DATA RETRIEVAL ROUTES
# ═════════════════════════════════════════════

@app.route("/attendance/today", methods=["GET"])
def attendance_today():
    return jsonify(get_today())


@app.route("/attendance/history", methods=["GET"])
def attendance_history():
    name = request.args.get("name")
    records = get_attendance(name)
    return jsonify(records)


@app.route("/stats", methods=["GET"])
def stats():
    return jsonify(get_stats())


# ═════════════════════════════════════════════
#  MANAGEMENT ROUTES
# ═════════════════════════════════════════════

@app.route("/people", methods=["GET"])
def people():
    return jsonify(list_people())


@app.route("/people/<name>", methods=["DELETE"])
def remove_person(name):
    return jsonify(delete_face(name))


@app.route("/attendance/<id>", methods=["DELETE"])
def remove_record(id):
    return jsonify(delete_record(id))


@app.route("/clear_today", methods=["POST"])
def reset_today():
    return jsonify(clear_today())


# ═════════════════════════════════════════════
#  HYBRID SYNC ROUTES
# ═════════════════════════════════════════════

@app.route("/sync/attendance", methods=["POST"])
def sync_attendance():
    """
    Receives a list of attendance records from localStorage.
    Checks for duplicates by (name, timestamp) and inserts new ones.
    """
    records = request.json
    if not isinstance(records, list):
        return jsonify({"status": "error", "msg": "Expected list of records"}), 400

    added = 0
    skipped = 0
    from database import is_duplicate
    
    for r in records:
        name = r.get("name")
        ts_val = r.get("timestamp") or r.get("time") # Some older logs might use 'time'
        status = r.get("status", "present")
        
        # Check if we have enough to mark
        if not name or not ts_val:
            skipped += 1
            continue
            
        # Deduplicate
        if is_duplicate(name, ts_val):
            skipped += 1
            continue
            
        # Insert
        mark_attendance(name, status=status, timestamp=ts_val)
        added += 1

    return jsonify({
        "status": "success",
        "added": added,
        "skipped": skipped,
        "msg": f"Synced {added} records ({skipped} skipped/duplicates)"
    })


@app.route("/sync/users", methods=["POST"])
def sync_users():
    """
    Receives current user list for backup/sync.
    Currently just pings back. In full impl, this would sync descriptors.
    """
    users = request.json
    # Logic for syncing user metadata could go here
    return jsonify({"status": "success", "count": len(users)})


# ── GET /export   → downloads CSV
@app.route("/export", methods=["GET"])
def export_csv():
    filter_date = request.args.get("date")
    if filter_date:
        records = get_today()
    else:
        records = get_attendance()

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["id", "name", "timestamp", "date", "status"])
    writer.writeheader()
    writer.writerows(records)

    filename = f"attendance_{filter_date or 'all'}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


# ═════════════════════════════════════════════
#  HEALTH
# ═════════════════════════════════════════════

@app.route("/ping", methods=["GET"])
def ping():
    data  = load_encodings()
    stats = get_stats()
    return jsonify({
        "status":           "ok",
        "registered_faces": len(set(data["names"])),
        "total_records":    sum(s["total"] for s in stats)
    })


# ─────────────────────────────────────────────

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=True)