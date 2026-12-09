# Face Recognition Attendance System

**Live web app: [faceattend-p61b.onrender.com](https://faceattend-p61b.onrender.com)** · Version 3.0

Works on phones, tablets and computers. The landing page is public. The app itself needs an admin sign-in, because it holds private student data (see [Admin sign-in](#admin-sign-in)).

An attendance system that recognises **several students at once** from a webcam and marks them present automatically. It uses deep-learning face models that can tell **similar-looking people apart** (for example two bearded students). All data is stored **online in Supabase**, with nothing kept on the PC.

It comes in two versions that share the same online data:
- **Web app** for any device with a browser camera (front or back camera on phones).
- **Windows desktop app** built with Tkinter.

![Home](docs/screenshots/home.jpg)

## Features

- **Multi-face recognition**: every person in front of the camera gets their own box with name, roll number, ID and department.
- **Look-alike safe**: a name is shown only when the match is strong *and* clearly better than the next-closest student. Otherwise the app says "Not sure" instead of guessing.
- **Automatic attendance**: recognised students are marked present once per day.
- **Attendance reports**: present/absent for any date, search, manual marking, and CSV export.
- **Student management**: add, update, delete and search students. Photo samples are captured in the app.
- **Online storage**: students, attendance, face photos and trained faceprints all live in Supabase.
- **Secure**: admin login, and Row Level Security so only signed-in admins can read or change data.

## Screenshots

| Student management | Attendance report |
|---|---|
| ![Students](docs/screenshots/student.jpg) | ![Attendance](docs/screenshots/attendance.jpg) |
| **Face detector** | **Help desk** |
| ![Face detector](docs/screenshots/face_detector.jpg) | ![Help desk](docs/screenshots/help_desk.jpg) |

## How it works

```
Webcam frame
   │
   ├─ YuNet detector ───────► every face in the frame (box + 5 landmarks)
   │
   ├─ SFace recogniser ─────► 128-number "faceprint" per face
   │
   ├─ Gallery match ────────► best student per face, one student per face,
   │                          must pass a similarity threshold and margin
   │
   ├─ Tracker ──────────────► name confirmed only after winning most recent frames
   │
   └─ Supabase ─────────────► attendance row (once per student per day)
```

The thresholds were tuned on real sample photos. A look-alike who is not registered scored at most 0.55 similarity, while the same person always scored above 0.79, so the app accepts matches from **0.60** upward.

## Tech stack

| Part | Technology |
|---|---|
| Language | Python 3.12 |
| UI | Tkinter |
| Face detection | OpenCV YuNet |
| Face recognition | OpenCV SFace |
| Database | Supabase Postgres |
| File storage | Supabase Storage (private buckets) |
| Auth | Supabase Auth + Row Level Security |

## Getting started

### 1. Install

```bash
git clone <this-repo-url>
cd <repo-folder>
pip install -r requirements.txt
```

The two face models (about 39 MB) are downloaded automatically from the official [OpenCV Zoo](https://github.com/opencv/opencv_zoo) the first time you use the camera.

### 2. Set up Supabase (only for your own copy)

1. Create a free project at [supabase.com](https://supabase.com).
2. Open **SQL Editor** and run [`supabase/schema.sql`](supabase/schema.sql).
3. Go to **Authentication → Users → Add user**, create your admin account, then make it an admin:
   ```sql
   insert into public.app_admins (user_id)
   select id from auth.users where email = 'you@example.com';
   ```
4. Point the app at your project:
   ```bash
   set SUPABASE_URL=https://<your-project>.supabase.co
   set SUPABASE_KEY=<your publishable key>
   ```

### Admin sign-in

The web app and the desktop app use the **same admin account**: an email and password created in Supabase (step 3 above). No login details are stored in this repository.

- **Web:** open [faceattend-p61b.onrender.com/login](https://faceattend-p61b.onrender.com/login) and sign in.
- **Desktop:** the login window opens when you start `main.py`.

**Change the password** (when you know the current one):

```bash
python change_password.py
```

**Forgot the password?** In Supabase open **SQL Editor**, then run this with your admin email and a new password of your choice:

```sql
update auth.users
set encrypted_password = crypt('YOUR-NEW-PASSWORD', gen_salt('bf'))
where email = 'you@example.com';
```

The new password works right away in both the web and desktop apps.

**Add another admin:** create the user in **Authentication → Users → Add user**, then run the `insert into public.app_admins ...` query from step 3 with their email. Accounts that are not in `app_admins` cannot see any data, even if they can sign in.

### 3. Run

```bash
python main.py
```

Log in with your admin account, then:

1. **Student Details**: add a student, then **Take Photo Sample** (60 photos, one person in front of the camera).
2. **Train Data**: builds faceprints for all students.
3. **Face Detector**: recognises everyone in front of the camera and marks attendance.
4. **Attendance**: view, search, mark manually, or export to CSV.

Camera windows close with the **X** button or **Esc**. Every page has a **Home** button.

### Web version

Run it locally:

```bash
pip install -r requirements-web.txt
python -m flask --app webapp.app run
```

Then open http://localhost:5000. Browsers only allow the camera on `localhost` or over HTTPS.

**Deploy on Render:** the repo includes a `render.yaml` Blueprint. In Render choose **New > Blueprint**, pick this repository and deploy. It installs the packages, downloads the face models and starts the app with gunicorn. Set `SUPABASE_URL` / `SUPABASE_KEY` there if you use your own Supabase project.

The free Render plan sleeps after 15 minutes without visitors, so the first visit after that takes about a minute.

## Project structure

```
main.py              Home page and navigation
login.py             Admin login window
student.py           Student management + photo capture
train.py             Builds faceprints from the photos
face_recognition.py  Live multi-face recognition and attendance marking
attendance.py        Attendance report page
help_desk.py         User guide and support page
developer.py         About the developer
face_engine.py       YuNet + SFace engine, matching rules, tracker
db.py                All Supabase database and storage calls
ui_common.py         Home button and camera window helpers
config.py            Supabase settings and app details
change_password.py   Change the admin password
supabase/schema.sql  Database tables, security rules and storage buckets
webapp/app.py        Web app pages and API (Flask)
webapp/recognizer.py Face recognition and photo enrollment for the web app
webapp/templates/    Web pages (landing page, dashboard, students, camera, records)
webapp/static/       Styles and browser camera script
render.yaml          Render deployment settings
```

## Version history

- **3.0** - Web version: works on phones, tablets and computers from the browser camera, with a landing page, dashboard, student management, face photo capture, live attendance and records with CSV export. Live on Render.
- **2.0** - Deep-learning face engine (YuNet + SFace) that recognises several people at once and tells look-alikes apart. All data moved online to Supabase, with admin login. Attendance, Help Desk and Developer pages completed.
- **1.0** - Original desktop app with Haar cascade detection, LBPH recognition and a local MySQL database.

## Privacy

Face photos are biometric data. This repository contains **no student photos and no student records**:
- Students' face photos and faceprints are stored only in a private Supabase bucket that only signed-in admins can access. The `images/` folder is listed in `.gitignore`.
- The screenshots in `docs/screenshots` show only the app's own design images, with empty student tables.
- The live web app shows no student data until an admin signs in.

The publishable key in `config.py` is meant to be public. Data access is enforced by Row Level Security.

## Author

**Abdullah**, Python Developer
