"""All online storage for the app: Supabase database + Supabase Storage.

Nothing is kept on disk. Face photos and the trained faceprints live in private
Storage buckets; student records and attendance live in Postgres tables.
"""
import io
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import httpx
import numpy as np
from postgrest import SyncPostgrestClient
from storage3 import SyncStorageClient
from supabase import create_client

import config

_client = None
_local = threading.local()


def _retry(fn, tries=4):
    """Retry network calls that fail from a dropped connection or timeout."""
    for attempt in range(tries):
        try:
            return fn()
        except httpx.TransportError:
            if attempt == tries - 1:
                raise
            time.sleep(1 + attempt)

STUDENT_FIELDS = ("dep", "course", "year", "semester", "student_id", "name", "division",
                  "roll", "gender", "dob", "email", "phone", "address", "teacher", "photo_sample")


class _UserClient:
    """Database + storage access with one signed-in user's token (used by the web app,
    where many users share one server and each request runs as its own user)."""

    def __init__(self, token):
        headers = {"apikey": config.SUPABASE_KEY, "Authorization": f"Bearer {token}"}
        self.postgrest = SyncPostgrestClient(f"{config.SUPABASE_URL}/rest/v1", headers=headers)
        self.storage = SyncStorageClient(f"{config.SUPABASE_URL}/storage/v1/", headers)

    def table(self, name):
        return self.postgrest.from_(name)

    def rpc(self, fn, params=None):
        return self.postgrest.rpc(fn, params or {})


@contextmanager
def as_user(token):
    """Run the db functions inside this block as the user who owns `token`."""
    previous = getattr(_local, "user_token", None)
    _local.user_token = token
    try:
        yield
    finally:
        _local.user_token = previous


def client():
    token = getattr(_local, "user_token", None)
    if token:
        if getattr(_local, "user_client_token", None) != token:
            _local.user_client = _UserClient(token)
            _local.user_client_token = token
        return _local.user_client
    global _client
    if _client is None:
        _client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
    return _client


def _pool_map(fn, items, workers):
    """Run fn over items in parallel threads, as the same user as the caller."""
    token = getattr(_local, "user_token", None)

    def run(item):
        _local.user_token = token
        return fn(item)

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(run, items))


# ---------- auth ----------
def sign_in(email, password):
    """Sign in and confirm the account is an app admin. Raises on failure."""
    client().auth.sign_in_with_password({"email": email, "password": password})
    if not client().rpc("is_admin").execute().data:
        client().auth.sign_out()
        raise PermissionError("This account is not an admin of the app.")


# ---------- students ----------
def fetch_students():
    return client().table("student").select("*").order("student_id").execute().data


def get_student(student_id):
    rows = client().table("student").select("*").eq("student_id", student_id).execute().data
    return rows[0] if rows else None


def add_student(row):
    client().table("student").insert(row).execute()


def update_student(student_id, row):
    row = {k: v for k, v in row.items() if k != "student_id"}
    client().table("student").update(row).eq("student_id", student_id).execute()


def delete_student(student_id):
    delete_faces(student_id)
    client().table("student").delete().eq("student_id", student_id).execute()


# ---------- attendance ----------
def mark_attendance(student_id, day=None):
    """Mark a student present once per day (today if no day given); repeats are ignored."""
    row = {"student_id": student_id}
    if day:
        row["day"] = str(day)
    client().table("attendance").upsert(
        row, on_conflict="student_id,day", ignore_duplicates=True
    ).execute()


def fetch_attendance(day=None):
    """Attendance rows with the student's name/roll/department, newest first."""
    q = client().table("attendance").select("id, student_id, day, marked_at, status, student(name, roll, dep)")
    if day:
        q = q.eq("day", str(day))
    return q.order("day", desc=True).order("marked_at", desc=True).limit(5000).execute().data


def delete_attendance(record_id):
    client().table("attendance").delete().eq("id", record_id).execute()


# ---------- face photos ----------
def _faces():
    """Faces bucket. Each thread gets its own connection: sharing one HTTP/2
    connection between threads drops uploads ("EOF occurred in violation of protocol")."""
    if getattr(_local, "user_token", None) or threading.current_thread() is threading.main_thread():
        return client().storage.from_(config.FACES_BUCKET)
    session = client().auth.get_session()
    token = session.access_token if session else config.SUPABASE_KEY
    if getattr(_local, "token", None) != token:
        _local.storage = SyncStorageClient(
            f"{config.SUPABASE_URL}/storage/v1/",
            {"apikey": config.SUPABASE_KEY, "Authorization": f"Bearer {token}"})
        _local.token = token
    return _local.storage.from_(config.FACES_BUCKET)


def list_faces(prefix=""):
    names, offset = [], 0
    while True:
        batch = _faces().list("", {"limit": 1000, "offset": offset, "search": prefix})
        names += [f["name"] for f in batch if f["name"].endswith(".jpg")]
        if len(batch) < 1000:
            return names
        offset += 1000


def upload_face(student_id, n, jpg_bytes):
    _retry(lambda: _faces().upload(f"user.{student_id}.{n}.jpg", jpg_bytes,
                                   {"content-type": "image/jpeg", "upsert": "true"}))


def upload_faces(student_id, jpg_list, workers=6):
    """Upload many photos of one student in parallel, numbered 1..N."""
    _pool_map(lambda nb: upload_face(student_id, nb[0], nb[1]), list(enumerate(jpg_list, 1)), workers)


def delete_faces(student_id):
    names = [n for n in list_faces(f"user.{student_id}.") if n.split(".")[1] == str(student_id)]
    for i in range(0, len(names), 100):
        _faces().remove(names[i:i + 100])


def download_faces(names, workers=6):
    """Download many photos in parallel. Returns list of (name, bytes)."""
    return list(zip(names, _pool_map(lambda n: _retry(lambda: _faces().download(n)), names, workers)))


# ---------- trained faceprints ----------
def save_embeddings(ids, feats):
    """Upload all students' faceprints (compressed numpy file, kept in memory)."""
    buf = io.BytesIO()
    np.savez_compressed(buf, ids=np.asarray(ids, np.int32), feats=np.asarray(feats, np.float32))
    client().storage.from_(config.MODELS_BUCKET).upload(
        config.MODEL_PATH, buf.getvalue(), {"content-type": "application/octet-stream", "upsert": "true"})


def load_embeddings():
    """Returns (ids, feats) downloaded from online storage."""
    data = np.load(io.BytesIO(client().storage.from_(config.MODELS_BUCKET).download(config.MODEL_PATH)))
    return data["ids"], data["feats"]


def load_embeddings_or_empty():
    """Like load_embeddings, but (empty, empty) when nothing has been trained yet."""
    try:
        return load_embeddings()
    except Exception as exc:          # storage returns "not found" before the first training
        if "not found" in str(exc).lower() or "404" in str(exc):
            return np.zeros(0, np.int32), np.zeros((0, 128), np.float32)
        raise


def set_student_embeddings(student_id, feats):
    """Replace one student's faceprints in the trained file (other students untouched)."""
    ids, all_feats = load_embeddings_or_empty()
    keep = ids != int(student_id)
    new_ids = np.concatenate([ids[keep], np.full(len(feats), int(student_id), np.int32)])
    new_feats = np.concatenate([all_feats[keep].reshape(-1, 128),
                                np.asarray(feats, np.float32).reshape(-1, 128)])
    save_embeddings(new_ids, new_feats)
    return new_ids, new_feats
