"""Face recognition for the web app.

The browser sends camera frames as JPEG images; the server finds and names every face
with the same YuNet + SFace engine and matching rules as the desktop app.
"""
import threading
import time
import uuid

import cv2
import numpy as np

import db
from face_engine import UNKNOWN, UNSURE, FaceEngine, FaceTracker, Gallery, crop_sample

MAX_SIDE = 640            # frames are shrunk to this size before detection
GALLERY_TTL = 300         # re-read trained faceprints every 5 minutes (desktop may retrain)
STUDENTS_TTL = 60
STREAM_TTL = 120          # forget a camera session after 2 idle minutes
MIN_SAMPLES = 8           # good photos needed to enroll a student

_engine = None
_engine_lock = threading.Lock()     # OpenCV models are not thread-safe
_cache_lock = threading.Lock()
_gallery = {"value": None, "at": 0.0}
_students = {"value": None, "at": 0.0}
_streams = {}                       # stream id -> {"tracker", "marked", "seen"}


def engine():
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = FaceEngine()
    return _engine


def decode(jpg_bytes):
    img = cv2.imdecode(np.frombuffer(jpg_bytes, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("The image could not be read.")
    scale = MAX_SIDE / max(img.shape[:2])
    if scale < 1:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return img


# ---------- cached data (shared by all signed-in admins) ----------
def gallery():
    with _cache_lock:
        if _gallery["value"] is None or time.time() - _gallery["at"] > GALLERY_TTL:
            ids, feats = db.load_embeddings_or_empty()
            _gallery["value"] = Gallery(ids, feats) if len(ids) else None
            _gallery["at"] = time.time()
        return _gallery["value"]


def set_gallery(ids, feats):
    with _cache_lock:
        _gallery["value"] = Gallery(ids, feats) if len(ids) else None
        _gallery["at"] = time.time()


def students():
    with _cache_lock:
        if _students["value"] is None or time.time() - _students["at"] > STUDENTS_TTL:
            _students["value"] = {s["student_id"]: s for s in db.fetch_students()}
            _students["at"] = time.time()
        return _students["value"]


def forget_students():
    with _cache_lock:
        _students["value"] = None


# ---------- live recognition ----------
def _stream(stream_id):
    now = time.time()
    with _cache_lock:
        return _stream_locked(stream_id, now)


def _stream_locked(stream_id, now):
    for key in [k for k, v in _streams.items() if now - v["seen"] > STREAM_TTL]:
        _streams.pop(key, None)
    if stream_id not in _streams:
        _streams[stream_id] = {"tracker": FaceTracker(), "marked": {}, "seen": now,
                               "lock": threading.Lock()}
    s = _streams[stream_id]
    s["seen"] = now
    return s


def new_stream_id():
    return uuid.uuid4().hex


def recognize(jpg_bytes, stream_id, mark=True):
    img = decode(jpg_bytes)
    eng = engine()
    with _engine_lock:
        faces = eng.detect(img)
        feats = [eng.embed(img, f) for f in faces]
    gal = gallery()
    people = students()
    raw = gal.match_all(feats) if (gal and feats) else [(UNKNOWN, 0.0)] * len(faces)
    boxes = [tuple(int(v) for v in f[:4]) for f in faces]

    stream = _stream(stream_id)
    with stream["lock"]:
        stable = stream["tracker"].update(boxes, raw)

    out = []
    for box, (_, score), label in zip(boxes, raw, stable):
        face = {"box": box, "score": round(float(score) * 100)}
        if label in (UNKNOWN, UNSURE, "checking") or label not in people:
            face["status"] = label if label in (UNKNOWN, UNSURE, "checking") else UNKNOWN
        else:
            s = people[label]
            face.update(status="known", student_id=label, name=s["name"], roll=s.get("roll") or "",
                        dep=s.get("dep") or "")
            if mark and label not in stream["marked"]:
                db.mark_attendance(label)
                stream["marked"][label] = s["name"]
                face["just_marked"] = True
        out.append(face)
    return {"width": img.shape[1], "height": img.shape[0], "faces": out,
            "present": list(stream["marked"].values())}


# ---------- enrolling a student's face ----------
def enroll(student_id, frames):
    """frames: list of JPEG bytes from the browser camera. Keeps only frames with exactly
    one clear face, stores them as the student's photos and updates the faceprints."""
    eng = engine()
    crops, feats, skipped = [], [], 0
    for jpg in frames:
        try:
            img = decode(jpg)
        except ValueError:
            skipped += 1
            continue
        with _engine_lock:
            faces = eng.detect(img)
            if len(faces) != 1:
                skipped += 1
                continue
            feats.append(eng.embed(img, faces[0]))
        ok, buf = cv2.imencode(".jpg", crop_sample(img, faces[0]), [cv2.IMWRITE_JPEG_QUALITY, 90])
        crops.append(buf.tobytes())
    if len(crops) < MIN_SAMPLES:
        raise ValueError(f"Only {len(crops)} clear photos with exactly one face were captured "
                         f"(need {MIN_SAMPLES}). Use good light, face the camera and make sure "
                         f"nobody else is in the picture, then try again.")
    db.delete_faces(student_id)
    db.upload_faces(student_id, crops)
    ids, all_feats = db.set_student_embeddings(student_id, feats)
    set_gallery(ids, all_feats)
    return len(crops), skipped


def remove_student(student_id):
    ids, feats = db.set_student_embeddings(student_id, [])
    set_gallery(ids, feats)
