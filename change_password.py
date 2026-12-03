"""Change the admin password used to log in to the app.

Run:  py -3.12 change_password.py
"""
import getpass

import db

email = input("Admin email: ").strip()
db.sign_in(email, getpass.getpass("Current password: "))

new = getpass.getpass("New password (min 6 characters): ")
if len(new) < 6:
    raise SystemExit("Password too short. Nothing changed.")
if new != getpass.getpass("Repeat new password: "):
    raise SystemExit("Passwords do not match. Nothing changed.")

db.client().auth.update_user({"password": new})
print("Password changed. Use the new password next time you log in.")
