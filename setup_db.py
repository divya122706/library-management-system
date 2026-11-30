"""Create the tables, the first admin account and (optionally) sample data.

Usage:  python setup_db.py [--sample] [--admin-user NAME]
The password is read from LMS_ADMIN_PASSWORD or prompted for (never echoed or stored in plaintext).
Prerequisite: the database and MySQL user already exist (see README, step 2).
"""
import argparse
import getpass
import os
import re
import sys
from pathlib import Path

from lms import config, dao
from lms.database import BusinessError, DatabaseError, session
from lms.security import hash_password

SAMPLE_BOOKS = [
    ("Clean Code", "Robert C. Martin", "Programming", 3),
    ("Python Crash Course", "Eric Matthes", "Programming", 2),
    ("Introduction to Algorithms", "Thomas H. Cormen", "Computer Science", 2),
    ("The Pragmatic Programmer", "Andrew Hunt", "Programming", 1),
    ("Atomic Habits", "James Clear", "Self-help", 4),
    ("A Brief History of Time", "Stephen Hawking", "Science", 2),
]
SAMPLE_USERS = [
    ("Asha Verma", "asha@example.com", "9876500001"),
    ("Rohan Mehta", "rohan@example.com", "9876500002"),
    ("Priya Nair", "priya@example.com", None),
]


def schema_statements():
    text = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    text = "\n".join(l for l in text.splitlines() if not l.strip().startswith("--"))
    for stmt in (s.strip() for s in text.split(";")):
        # Database creation/selection is handled by README step 2 and the connection settings.
        if stmt and not re.match(r"(?i)(CREATE DATABASE|USE)\b", stmt):
            yield stmt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="store_true", help="insert sample books and users")
    parser.add_argument("--admin-user", default="admin")
    args = parser.parse_args()

    try:
        with session() as cur:
            for stmt in schema_statements():
                cur.execute(stmt)
        print(f"Tables ready in database '{config.DB_NAME}'.")

        if dao.get_admin(args.admin_user):
            print(f"Admin '{args.admin_user}' already exists - left unchanged.")
        else:
            password = os.getenv("LMS_ADMIN_PASSWORD") or getpass.getpass(
                f"Choose a password for admin '{args.admin_user}' (min 8 chars): ")
            if len(password) < 8:
                sys.exit("Password must be at least 8 characters.")
            dao.create_admin(args.admin_user, hash_password(password))
            print(f"Admin '{args.admin_user}' created.")

        if args.sample:
            if dao.list_books() or dao.list_users():
                print("Sample data skipped: books/users already exist.")
            else:
                for title, author, category, qty in SAMPLE_BOOKS:
                    dao.add_book(title, author, category, qty)
                for name, email, phone in SAMPLE_USERS:
                    dao.add_user(name, email, phone, True)
                print("Sample data inserted.")
    except (DatabaseError, BusinessError) as exc:
        sys.exit(f"Setup failed:\n{exc}")


if __name__ == "__main__":
    main()
