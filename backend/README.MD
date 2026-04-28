# FaceAttend AI — Biometric Attendance System

A face-recognition attendance system with two components:

| Component | Tech | Storage |
|-----------|------|---------|
| `index.html` (Frontend) | face-api.js + vanilla JS | localStorage (browser) |
| `app.py` (Backend API) | Flask + face_recognition | SQLite (`attendance.db`) + `encodings.pkl` |

> **Note:** The frontend and backend are independent systems.  
> The frontend works fully offline in the browser.  
> The backend provides a REST API for server-side face recognition and persistent attendance records.

---

## Quick Start — Backend

### 1. Install dependencies

**Windows** (dlib needs a pre-built wheel):
```
pip install dlib‑<version>‑cp<pyver>‑win_amd64.whl
pip install -r requirements.txt
```

**Linux / macOS** (compiles dlib from source):
```
pip install cmake
pip install -r requirements.txt
```

### 2. Run the serverpython --version
```
python app.py
```
Server starts at `http://localhost:5000`  
To use a different port: `PORT=8080 python app.py`

### 3. Open the frontend
Just open `index.html` in Chrome or Firefox — no server needed for the frontend.

---

## Backend API Reference

### Face Routes

| Method | Endpoint | Body | Description |
|--------|----------|------|-------------|
| POST | `/register` | `{ name, image }` | Register a face (base64 image) |
| POST | `/recognize` | `{ image }` | Identify a face + mark attendance |
| GET | `/people` | — | List all registered people |
| POST | `/delete-face` | `{ name }` | Remove all encodings for a person |
| POST | `/rename-face` | `{ old_name, new_name }` | Rename a person |
| POST | `/clear-faces` | — | Wipe all face encodings |

### Attendance Routes

| Method | Endpoint | Params | Description |
|--------|----------|--------|-------------|
| GET | `/attendance` | `?date=YYYY-MM-DD&name=X` | Fetch records (filterable) |
| GET | `/attendance/today` | — | Today's records only |
| GET | `/attendance/stats` | — | Per-person totals |
| POST | `/attendance/mark` | `{ name, status }` | Manual attendance entry |
| DELETE | `/attendance/<id>` | — | Delete a record by ID |
| POST | `/attendance/clear-today` | — | Wipe today's records |
| GET | `/export` | `?date=YYYY-MM-DD` | Download CSV |

### Health
```
GET /ping   →  { status, registered_faces, total_records }
```

---

## Migrating from the old JSON system

If you have an old `attendance_log.json` file:
```
python migrate.py
```
This is a one-time operation — run it once, then delete the script.

---

## Project Structure

```
FaceAttend-AI/
├── index.html          # Standalone frontend (face-api.js + localStorage)
├── app.py              # Flask REST API
├── database.py         # SQLite attendance helpers
├── face_engine.py      # face_recognition wrapper
├── migrate.py          # One-time JSON → SQLite migration
├── requirements.txt    # Python dependencies
├── attendance.db       # Auto-created on first run (gitignored)
└── encodings.pkl       # Face encodings store (gitignored)
```