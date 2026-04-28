import face_recognition
import numpy as np
import pickle
import os

ENCODING_FILE = "encodings.pkl"


# ─────────────────────────────────────────────
#  LOAD / SAVE
# ─────────────────────────────────────────────

def load_encodings():
    if not os.path.exists(ENCODING_FILE):
        return {"names": [], "encodings": []}
    with open(ENCODING_FILE, "rb") as f:
        return pickle.load(f)


def save_encodings(data):
    with open(ENCODING_FILE, "wb") as f:
        pickle.dump(data, f)


# ─────────────────────────────────────────────
#  REGISTER  (add a new person)
# ─────────────────────────────────────────────

def register_face(name, image):
    """
    Registers a face from a cv2 BGR image.
    If the name already exists, it ADDS another encoding
    (multiple photos per person = better accuracy).
    """
    if not name:
        return {"status": "error", "msg": "Name cannot be empty"}

    data = load_encodings()
    rgb  = image[:, :, ::-1]                        # BGR → RGB
    boxes = face_recognition.face_locations(rgb)

    if len(boxes) == 0:
        return {"status": "error", "msg": "No face detected in the image"}

    if len(boxes) > 1:
        return {"status": "error", "msg": f"{len(boxes)} faces detected — use a single-person photo"}

    enc = face_recognition.face_encodings(rgb, boxes)[0]

    data["names"].append(name)
    data["encodings"].append(enc)
    save_encodings(data)

    count = data["names"].count(name)
    return {
        "status": "success",
        "msg":    f"{name} registered ({count} photo(s) on file)"
    }


# ─────────────────────────────────────────────
#  RECOGNIZE  (identify a face)
# ─────────────────────────────────────────────

def recognize_face(image, tolerance=0.50):
    """
    Identifies who is in the image.
    Returns name + confidence, or status='unknown'.
    """
    data = load_encodings()

    if not data["encodings"]:
        return {"status": "error", "msg": "No users registered yet"}

    rgb   = image[:, :, ::-1]
    boxes = face_recognition.face_locations(rgb)

    if len(boxes) == 0:
        return {"status": "error", "msg": "No face detected"}

    enc = face_recognition.face_encodings(rgb, boxes)
    if not enc:
        return {"status": "error", "msg": "Could not compute face encoding"}

    distances = face_recognition.face_distance(data["encodings"], enc[0])
    best      = int(np.argmin(distances))
    matches   = face_recognition.compare_faces(data["encodings"], enc[0], tolerance=tolerance)

    if matches[best]:
        confidence = round(float(1 - distances[best]) * 100, 1)
        return {
            "status":     "success",
            "name":       data["names"][best],
            "confidence": confidence          # e.g. 87.4  (percent)
        }

    return {"status": "unknown", "msg": "Face not recognised"}


# ─────────────────────────────────────────────
#  LIST  (all registered people)
# ─────────────────────────────────────────────

def list_people():
    """
    Returns unique names + how many photos each has.
    """
    data = load_encodings()
    counts = {}
    for name in data["names"]:
        counts[name] = counts.get(name, 0) + 1

    people = [{"name": n, "photos": c} for n, c in sorted(counts.items())]
    return {
        "status": "success",
        "count":  len(people),
        "people": people
    }


# ─────────────────────────────────────────────
#  DELETE  (remove a person entirely)
# ─────────────────────────────────────────────

def delete_face(name):
    """
    Deletes ALL encodings for the given name.
    """
    data = load_encodings()

    indices = [i for i, n in enumerate(data["names"]) if n == name]
    if not indices:
        return {"status": "error", "msg": f"'{name}' not found"}

    idx_set          = set(indices)
    data["names"]    = [n for i, n in enumerate(data["names"])    if i not in idx_set]
    data["encodings"]= [e for i, e in enumerate(data["encodings"]) if i not in idx_set]
    save_encodings(data)

    return {"status": "success", "msg": f"'{name}' deleted ({len(indices)} encoding(s) removed)"}


# ─────────────────────────────────────────────
#  RENAME  (update a person's name)
# ─────────────────────────────────────────────

def rename_face(old_name, new_name):
    """
    Renames all encodings from old_name → new_name.
    """
    if not new_name:
        return {"status": "error", "msg": "New name cannot be empty"}

    data = load_encodings()

    if old_name not in data["names"]:
        return {"status": "error", "msg": f"'{old_name}' not found"}

    data["names"] = [new_name if n == old_name else n for n in data["names"]]
    save_encodings(data)

    count = data["names"].count(new_name)
    return {"status": "success", "msg": f"Renamed '{old_name}' → '{new_name}' ({count} encoding(s))"}


# ─────────────────────────────────────────────
#  CLEAR ALL  (wipe everything — dangerous!)
# ─────────────────────────────────────────────

def clear_all_faces():
    save_encodings({"names": [], "encodings": []})
    return {"status": "success", "msg": "All face encodings cleared"}