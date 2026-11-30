# Library Management System (Python + Tkinter + MySQL)

Desktop app for librarians: books, members, borrowing/returns, dashboard and CSV-exportable reports.

## Screenshots
![Dashboard](screenshots/dashboard.png)
![Books](screenshots/books.png)
![Users](screenshots/users.png)

## Project structure
```
main.py            entry point (python main.py)
setup_db.py        creates tables, first admin, optional sample data
schema.sql         documented MySQL schema (tables, keys, constraints, indexes)
requirements.txt   mysql-connector-python
.env.example       configuration template (copy to .env - git-ignored)
lms/
  config.py        reads env vars / .env
  database.py      connections, transactional session(), friendly errors
  dao.py           ALL SQL (parameterized) - no Tkinter here
  security.py      PBKDF2-HMAC-SHA256 password hashing
  validation.py    input validation
  ui/              theme, widgets, login, dashboard, books, users, loans, reports, app
```

## Setup (clean environment)
Requirements: Python 3.9+ with Tkinter, MySQL 8.0.16+ (CHECK constraints are enforced from that version).
Tkinter ships with Python on Windows/macOS; on Debian/Ubuntu run `sudo apt install python3-tk`.

1. **Install dependencies**
   ```bash
   python -m venv .venv
   source .venv/bin/activate          # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Create the database and a MySQL user** (as MySQL root):
   ```sql
   CREATE DATABASE library_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'lms_user'@'localhost' IDENTIFIED BY 'choose-a-strong-password';
   GRANT ALL PRIVILEGES ON library_db.* TO 'lms_user'@'localhost';
   ```
3. **Configure**: `cp .env.example .env` and put the same user/password/database in `.env`.
4. **Create tables + first admin** (password is prompted, stored only as a salted hash):
   ```bash
   python setup_db.py --sample        # --sample adds demo books/users; omit for an empty library
   ```
   (Alternative to the tables step: `mysql -u root -p < schema.sql`, then create an admin with setup_db.py.)
5. **Launch**: `python main.py` and sign in with the admin you created.

## Using it
* **Dashboard** - cards for total/available copies, users, current and overdue loans.
* **Books** - search by title/author/category; add, edit, delete. Deleting is blocked while copies are on loan. Quantity can't drop below the copies currently out.
* **Users** - register, edit, deactivate (inactive users can't borrow), "View borrowed books" shows current and past loans.
* **Borrow / Return** - issue to an active user when copies are available (due date = today + loan days; default `LMS_LOAN_PERIOD_DAYS`, 14), return from the current-loans table. Overdue rows are red.
* **Reports** - popular books, overdue loans, inventory status, loan history, with filters and **Export CSV**.
* Click table headings to sort.

## Database schema
| Table | Purpose / key constraints |
|---|---|
| `admins` | `username` UNIQUE, `password_hash` (PBKDF2) |
| `books` | title, author, category, `quantity`, `available`; CHECK `0 <= available <= quantity`; indexes on title/author/category |
| `users` | name, `email` UNIQUE, phone, `registered_on`, `is_active`; CHECK email or phone present |
| `loans` | FK `book_id` (ON DELETE CASCADE), FK `user_id` (RESTRICT), issue/due/`return_date` (NULL = open); CHECK date order; indexes on (book, return_date), (user, return_date), due_date |

Issue and return run in one transaction with `SELECT ... FOR UPDATE` row locks, so stock and loan rows never diverge.

## Troubleshooting
* *"Cannot connect to MySQL..."* on the login screen: start MySQL and check `.env` (host, port, user, password, database).
* *"Table doesn't exist"*: run `python setup_db.py`.
* *"No admin account exists yet"*: run `python setup_db.py`.
* `ModuleNotFoundError: tkinter`: install your OS's Tk package (see above).
* Book cover images (Pillow) are optional and not used; the app needs no extra libraries.
