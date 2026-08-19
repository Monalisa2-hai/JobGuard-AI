"""
scripts/create_admin.py
-------------------------
Creates (or promotes) an admin account so you can log into /admin.

USAGE
-----
    python scripts/create_admin.py
"""

import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
load_dotenv()

from app import create_app, db
from app.models import User

app = create_app()

with app.app_context():
    print("=== Create / Promote Admin Account ===")
    name = input("Admin name: ").strip()
    email = input("Admin email: ").strip().lower()
    password = input("Admin password: ").strip()

    user = User.query.filter_by(email=email).first()
    if user:
        user.role = "admin"
        if password:
            user.set_password(password)
        db.session.commit()
        print(f"\nExisting user '{email}' promoted to admin.")
    else:
        user = User(name=name, email=email, role="admin")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        print(f"\nNew admin account created for '{email}'.")

    print("You can now log in at /login with this account and be redirected to /admin.")
