"""One-time move: upload the old local images/ folder to online storage.

Run:  py -3.12 upload_existing_images.py
Photos must be named user.<student_id>.<n>.jpg. Nothing is deleted locally.
"""
import getpass
import glob
import os
from concurrent.futures import ThreadPoolExecutor

import db
from config import asset

files = sorted(glob.glob(asset("images", "user.*.jpg")))
print(f"Found {len(files)} photos in images/")
if files:
    db.sign_in(input("Admin email: ").strip(), getpass.getpass("Admin password: "))

    def upload(path):
        _, sid, n, _ = os.path.basename(path).split(".")
        with open(path, "rb") as f:
            db.upload_face(int(sid), int(n), f.read())

    with ThreadPoolExecutor(6) as pool:
        for i, _ in enumerate(pool.map(upload, files), 1):
            if i % 50 == 0 or i == len(files):
                print(f"  uploaded {i}/{len(files)}")
    print(f"Done. {len(db.list_faces())} photos are now online. Open the app and click Train Data.")
