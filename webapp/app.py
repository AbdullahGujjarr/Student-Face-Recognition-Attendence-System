"""Web version of the Face Recognition Attendance System.

Works in any browser - phone, tablet or computer. The browser camera sends frames to
this server, which recognises faces with the same engine as the desktop app. All data
stays in the same Supabase project, so the web and desktop apps share students,
photos, faceprints and attendance.
"""
import csv
import io
import os
import secrets
import sys
import time
from datetime import date, datetime, timedelta, timezone
from functools import wraps

from flask import (Flask, Response, abort, flash, jsonify, redirect, render_template, request,
                   send_from_directory, session, url_for)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
import db  # noqa: E402
from webapp import recognizer  # noqa: E402

LOCAL_TZ = timezone(timedelta(hours=float(os.environ.get("APP_UTC_OFFSET", "5"))))   # Pakistan time
GITHUB_URL = "https://github.com/AbdullahGujjarr/Student-Face-Recognition-Attendence-System"
DEPARTMENTS = ("Computer Science", "IT", "Civil", "Mechanical")
COURSES = ("CS", "SE", "TE", "OOP", "IS")
YEARS = ("2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26", "2026-27")
SEMESTERS = tuple(f"Semester-{i}" for i in range(1, 9))
DIVISIONS = ("A", "B", "C")
GENDERS = ("Male", "Female", "Other")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("RENDER") is not None,   # HTTPS on Render
    PERMANENT_SESSION_LIFETIME=timedelta(days=7),
    MAX_CONTENT_LENGTH=25 * 1024 * 1024,
)


def today():
    return datetime.now(LOCAL_TZ).date()


@app.context_processor
def globals_for_templates():
    return {"signed_in": "access_token" in session, "email": session.get("email"),
            "version": config.APP_VERSION, "developer": config.DEVELOPER_NAME,
            "developer_role": config.DEVELOPER_ROLE, "github": GITHUB_URL,
            "help_email": config.HELP_EMAIL, "help_phone": config.HELP_PHONE}


# ---------- sign in ----------
def _auth():
    from supabase_auth import SyncGoTrueClient
    return SyncGoTrueClient(url=f"{config.SUPABASE_URL}/auth/v1", headers={"apikey": config.SUPABASE_KEY},
                            auto_refresh_token=False, persist_session=False)


def _store_session(s, email=None):
    session.permanent = True
    session["access_token"] = s.access_token
    session["refresh_token"] = s.refresh_token
    session["expires_at"] = s.expires_at or int(time.time()) + 3600
    if email:
        session["email"] = email


def _valid_token():
    if "access_token" not in session:
        return None
    if session.get("expires_at", 0) - time.time() < 60:
        try:
            _store_session(_auth().refresh_session(session["refresh_token"]).session)
        except Exception:
            session.clear()
            return None
    return session["access_token"]


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        token = _valid_token()
        if not token:
            if request.path.startswith("/api/"):
                return jsonify(error="Your session has ended. Please sign in again."), 401
            return redirect(url_for("login", next=request.full_path if request.args else request.path))
        with db.as_user(token):
            return view(*args, **kwargs)
    return wrapper


def _safe_next(target):
    return target if target and target.startswith("/") and not target.startswith("//") else None


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        try:
            result = _auth().sign_in_with_password({"email": email, "password": password})
        except Exception:
            flash("Wrong email or password.", "error")
            return render_template("login.html", email=email), 401
        with db.as_user(result.session.access_token):
            is_admin = db.client().rpc("is_admin").execute().data
        if not is_admin:
            flash("This account is not an admin of the app.", "error")
            return render_template("login.html", email=email), 403
        session.clear()
        _store_session(result.session, email)
        return redirect(_safe_next(request.args.get("next")) or url_for("dashboard"))
    if "access_token" in session:
        return redirect(url_for("dashboard"))
    return render_template("login.html", email="")


@app.post("/logout")
def logout():
    token = session.get("access_token")
    session.clear()
    if token:
        try:
            _auth().admin.sign_out(token)      # ends this login on Supabase too
        except Exception:
            pass
    flash("You have been signed out.", "info")
    return redirect(url_for("landing"))


# ---------- public pages ----------
@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/help")
def help_page():
    return render_template("help.html")


@app.route("/screenshots/<name>")
def screenshot(name):
    return send_from_directory(config.asset("docs", "screenshots"), name, max_age=86400)


@app.route("/healthz")
def health():
    return "ok"


# ---------- dashboard ----------
@app.route("/dashboard")
@login_required
def dashboard():
    students = db.fetch_students()
    present = db.fetch_attendance(today())
    enrolled = sum(1 for s in students if (s.get("photo_sample") or "") == "Yes")
    return render_template("dashboard.html", total=len(students), present=len(present),
                           absent=max(len(students) - len(present), 0), enrolled=enrolled,
                           recent=present[:8], day=today(), fmt_time=fmt_time)


# ---------- students ----------
def _student_form():
    f = request.form
    row = {k: (f.get(k) or "").strip() or None for k in db.STUDENT_FIELDS if k != "photo_sample"}
    errors = []
    try:
        row["student_id"] = int(f.get("student_id", ""))
        if row["student_id"] <= 0:
            raise ValueError
    except ValueError:
        errors.append("Student ID must be a positive whole number.")
    if not row["name"]:
        errors.append("Name is required.")
    if not row["dep"]:
        errors.append("Department is required.")
    return row, errors


def _choices():
    return dict(departments=DEPARTMENTS, courses=COURSES, years=YEARS, semesters=SEMESTERS,
                divisions=DIVISIONS, genders=GENDERS)


@app.route("/students")
@login_required
def students():
    q = request.args.get("q", "").strip().lower()
    rows = db.fetch_students()
    if q:
        rows = [s for s in rows if any(q in str(s.get(k) or "").lower()
                                       for k in ("name", "roll", "phone", "email", "student_id", "dep"))]
    return render_template("students.html", students=rows, q=request.args.get("q", ""))


@app.route("/students/new", methods=["GET", "POST"])
@login_required
def student_new():
    if request.method == "POST":
        row, errors = _student_form()
        if not errors and db.get_student(row["student_id"]):
            errors.append(f"Student ID {row['student_id']} is already used.")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("student_form.html", s=request.form, new=True, **_choices()), 400
        row["photo_sample"] = "No"
        db.add_student(row)
        recognizer.forget_students()
        flash(f"{row['name']} was added. Now take their face photos.", "success")
        return redirect(url_for("enroll", student_id=row["student_id"]))
    return render_template("student_form.html", s={}, new=True, **_choices())


@app.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def student_edit(student_id):
    s = db.get_student(student_id) or abort(404)
    if request.method == "POST":
        row, errors = _student_form()
        row["student_id"] = student_id
        errors = [e for e in errors if not e.startswith("Student ID")]
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("student_form.html", s={**request.form, "student_id": student_id},
                                   new=False, **_choices()), 400
        db.update_student(student_id, row)
        recognizer.forget_students()
        flash("Student details saved.", "success")
        return redirect(url_for("students"))
    return render_template("student_form.html", s=s, new=False, **_choices())


@app.post("/students/<int:student_id>/delete")
@login_required
def student_delete(student_id):
    s = db.get_student(student_id) or abort(404)
    db.delete_student(student_id)
    recognizer.remove_student(student_id)
    recognizer.forget_students()
    flash(f"{s['name']} and their photos were deleted.", "success")
    return redirect(url_for("students"))


@app.route("/students/<int:student_id>/enroll")
@login_required
def enroll(student_id):
    s = db.get_student(student_id) or abort(404)
    return render_template("enroll.html", s=s, min_samples=recognizer.MIN_SAMPLES)


@app.post("/api/students/<int:student_id>/enroll")
@login_required
def api_enroll(student_id):
    s = db.get_student(student_id)
    if not s:
        return jsonify(error="Student not found."), 404
    frames = [f.read() for f in request.files.getlist("frames")][:40]
    try:
        saved, skipped = recognizer.enroll(student_id, frames)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    db.update_student(student_id, {"photo_sample": "Yes"})
    recognizer.forget_students()
    return jsonify(saved=saved, skipped=skipped, name=s["name"])


# ---------- live recognition ----------
@app.route("/recognize")
@login_required
def recognize_page():
    trained = recognizer.gallery() is not None
    return render_template("recognize.html", stream_id=recognizer.new_stream_id(), trained=trained)


@app.post("/api/recognize")
@login_required
def api_recognize():
    frame = request.files.get("frame")
    stream_id = request.form.get("stream", "")
    if not frame or not (8 <= len(stream_id) <= 64):
        return jsonify(error="Missing camera frame."), 400
    try:
        return jsonify(recognizer.recognize(frame.read(), stream_id, request.form.get("mark") == "1"))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


# ---------- attendance ----------
def fmt_time(ts):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(LOCAL_TZ).strftime("%I:%M %p")
    except Exception:
        return ""


def _attendance_rows(day, show_all):
    records = db.fetch_attendance(None if show_all else day)
    rows = [{"record_id": r["id"], "student_id": r["student_id"],
             "name": (r.get("student") or {}).get("name", ""), "roll": (r.get("student") or {}).get("roll") or "",
             "dep": (r.get("student") or {}).get("dep") or "", "day": r["day"],
             "time": fmt_time(r["marked_at"]), "status": r["status"]} for r in records]
    students = db.fetch_students()
    if not show_all:
        marked = {r["student_id"] for r in rows}
        rows += [{"record_id": None, "student_id": s["student_id"], "name": s["name"], "roll": s.get("roll") or "",
                  "dep": s.get("dep") or "", "day": str(day), "time": "", "status": "Absent"}
                 for s in students if s["student_id"] not in marked]
    return rows, students


def _parse_day():
    try:
        return date.fromisoformat(request.values.get("day", ""))
    except ValueError:
        return today()


@app.route("/attendance")
@login_required
def attendance():
    show_all = request.args.get("all") == "1"
    day = _parse_day()
    rows, students = _attendance_rows(day, show_all)
    q = request.args.get("q", "").strip().lower()
    if q:
        rows = [r for r in rows if q in f"{r['name']} {r['roll']} {r['student_id']} {r['dep']}".lower()]
    present = sum(1 for r in rows if r["status"] == "Present")
    return render_template("attendance.html", rows=rows, students=students, day=day, show_all=show_all,
                           q=request.args.get("q", ""), present=present,
                           absent=sum(1 for r in rows if r["status"] == "Absent"), today=today())


@app.post("/attendance/mark")
@login_required
def attendance_mark():
    day = _parse_day()
    try:
        student_id = int(request.form.get("student_id", ""))
    except ValueError:
        flash("Choose a student first.", "error")
        return redirect(url_for("attendance", day=day))
    db.mark_attendance(student_id, day)
    flash("Marked present.", "success")
    return redirect(url_for("attendance", day=day))


@app.post("/attendance/<int:record_id>/delete")
@login_required
def attendance_delete(record_id):
    db.delete_attendance(record_id)
    flash("Attendance record deleted.", "success")
    return redirect(request.form.get("back") if _safe_next(request.form.get("back")) else url_for("attendance"))


@app.route("/attendance.csv")
@login_required
def attendance_csv():
    show_all = request.args.get("all") == "1"
    day = _parse_day()
    rows, _ = _attendance_rows(day, show_all)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Student ID", "Name", "Roll", "Department", "Date", "Time", "Status"])
    w.writerows([r["student_id"], r["name"], r["roll"], r["dep"], r["day"], r["time"], r["status"]] for r in rows)
    name = f"attendance_{'all' if show_all else day}.csv"
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", title="Page not found",
                           message="That page does not exist."), 404


@app.errorhandler(Exception)
def server_error(exc):
    from werkzeug.exceptions import HTTPException
    if isinstance(exc, HTTPException):
        return exc
    app.logger.exception("Unhandled error")
    if request.path.startswith("/api/"):
        return jsonify(error="Something went wrong on the server. Please try again."), 500
    return render_template("error.html", title="Something went wrong",
                           message="The server could not finish that request. Please try again."), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
