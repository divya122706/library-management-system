"""Data access layer: all SQL lives here (always parameterized). No Tkinter imports."""
from lms.database import BusinessError, fetch_all, fetch_one, session

# Loan status derived from dates. "Current" loans are Borrowed or Overdue.
LOAN_STATUS_SQL = (
    "CASE WHEN l.return_date IS NOT NULL THEN 'Returned' "
    "WHEN l.due_date < CURDATE() THEN 'Overdue' ELSE 'Borrowed' END"
)


def _like(term: str) -> str:
    """Escape LIKE wildcards in user input and wrap for a contains-search."""
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


# ----------------------------------------------------------------- admins
def get_admin(username):
    return fetch_one("SELECT id, username, password_hash FROM admins WHERE username = %s", (username,))


def admin_count():
    return fetch_one("SELECT COUNT(*) AS n FROM admins")["n"]


def create_admin(username, password_hash):
    with session() as cur:
        cur.execute("INSERT INTO admins (username, password_hash) VALUES (%s, %s)",
                    (username, password_hash))


# ------------------------------------------------------------------ books
_BOOK_SELECT = (
    "SELECT id, title, author, category, quantity, available, "
    "CASE WHEN available > 0 THEN 'Available' ELSE 'Unavailable' END AS status FROM books"
)


def list_books(search=""):
    sql, params = _BOOK_SELECT, []
    if search:
        sql += " WHERE title LIKE %s OR author LIKE %s OR category LIKE %s"
        params = [_like(search)] * 3
    return fetch_all(sql + " ORDER BY title", params)


def add_book(title, author, category, quantity):
    with session() as cur:
        cur.execute(
            "INSERT INTO books (title, author, category, quantity, available) "
            "VALUES (%s, %s, %s, %s, %s)", (title, author, category, quantity, quantity))


def update_book(book_id, title, author, category, quantity):
    with session() as cur:
        cur.execute("SELECT quantity, available FROM books WHERE id = %s FOR UPDATE", (book_id,))
        book = cur.fetchone()
        if not book:
            raise BusinessError("This book no longer exists.")
        on_loan = book["quantity"] - book["available"]
        if quantity < on_loan:
            raise BusinessError(
                f"{on_loan} copies are currently on loan, so the quantity cannot be below {on_loan}.")
        cur.execute(
            "UPDATE books SET title=%s, author=%s, category=%s, quantity=%s, available=%s WHERE id=%s",
            (title, author, category, quantity, quantity - on_loan, book_id))


def delete_book(book_id):
    with session() as cur:
        cur.execute("SELECT title FROM books WHERE id = %s FOR UPDATE", (book_id,))
        book = cur.fetchone()
        if not book:
            raise BusinessError("This book no longer exists.")
        cur.execute("SELECT COUNT(*) AS n FROM loans WHERE book_id = %s AND return_date IS NULL",
                    (book_id,))
        active = cur.fetchone()["n"]
        if active:
            raise BusinessError(
                f"'{book['title']}' cannot be deleted: {active} cop{'y is' if active == 1 else 'ies are'} "
                "currently on loan. Ask borrowers to return them first.")
        cur.execute("DELETE FROM books WHERE id = %s", (book_id,))  # returned-loan history cascades


def available_books():
    return fetch_all("SELECT id, title, author, available FROM books WHERE available > 0 ORDER BY title")


# ------------------------------------------------------------------ users
_USER_SELECT = (
    "SELECT id, name, email, phone, registered_on, is_active, "
    "CASE WHEN is_active = 1 THEN 'Active' ELSE 'Inactive' END AS status FROM users"
)


def list_users(search=""):
    sql, params = _USER_SELECT, []
    if search:
        sql += " WHERE name LIKE %s OR email LIKE %s OR phone LIKE %s"
        params = [_like(search)] * 3
    return fetch_all(sql + " ORDER BY name", params)


def add_user(name, email, phone, is_active):
    with session() as cur:
        cur.execute(
            "INSERT INTO users (name, email, phone, registered_on, is_active) "
            "VALUES (%s, %s, %s, CURDATE(), %s)", (name, email, phone, int(is_active)))


def update_user(user_id, name, email, phone, is_active):
    with session() as cur:
        cur.execute("UPDATE users SET name=%s, email=%s, phone=%s, is_active=%s WHERE id=%s",
                    (name, email, phone, int(is_active), user_id))


def active_users():
    return fetch_all("SELECT id, name FROM users WHERE is_active = 1 ORDER BY name")


def user_loans(user_id):
    return fetch_all(
        f"SELECT l.id AS loan_id, b.title, b.author, l.issue_date, l.due_date, l.return_date, "
        f"{LOAN_STATUS_SQL} AS status FROM loans l JOIN books b ON b.id = l.book_id "
        "WHERE l.user_id = %s ORDER BY l.issue_date DESC, l.id DESC", (user_id,))


# ------------------------------------------------------------------ loans
def issue_book(book_id, user_id, loan_days):
    """Issue one copy atomically. Returns the due date."""
    with session() as cur:
        cur.execute("SELECT title, available FROM books WHERE id = %s FOR UPDATE", (book_id,))
        book = cur.fetchone()
        if not book:
            raise BusinessError("Book not found.")
        if book["available"] < 1:
            raise BusinessError(f"No copies of '{book['title']}' are available right now.")
        cur.execute("SELECT name, is_active FROM users WHERE id = %s FOR UPDATE", (user_id,))
        user = cur.fetchone()
        if not user:
            raise BusinessError("User not found.")
        if not user["is_active"]:
            raise BusinessError(f"{user['name']} is inactive. Re-activate the user before issuing books.")
        cur.execute("SELECT 1 FROM loans WHERE book_id=%s AND user_id=%s AND return_date IS NULL LIMIT 1",
                    (book_id, user_id))
        if cur.fetchone():
            raise BusinessError(f"{user['name']} already has a copy of '{book['title']}'.")
        cur.execute(
            "INSERT INTO loans (book_id, user_id, issue_date, due_date) "
            "VALUES (%s, %s, CURDATE(), DATE_ADD(CURDATE(), INTERVAL %s DAY))",
            (book_id, user_id, loan_days))
        loan_id = cur.lastrowid
        cur.execute("UPDATE books SET available = available - 1 WHERE id = %s", (book_id,))
        cur.execute("SELECT due_date FROM loans WHERE id = %s", (loan_id,))
        return cur.fetchone()["due_date"]


def return_loan(loan_id):
    with session() as cur:
        cur.execute("SELECT book_id, return_date FROM loans WHERE id = %s FOR UPDATE", (loan_id,))
        loan = cur.fetchone()
        if not loan:
            raise BusinessError("Loan not found.")
        if loan["return_date"] is not None:
            raise BusinessError("This loan is already closed (the book was returned).")
        cur.execute("UPDATE loans SET return_date = CURDATE() WHERE id = %s", (loan_id,))
        cur.execute("UPDATE books SET available = available + 1 WHERE id = %s", (loan["book_id"],))


def loan_history(status="All", date_from=None, date_to=None, search=""):
    """status: All | Current | Overdue | Returned. Dates filter on issue_date."""
    where, params = [], []
    if status == "Current":
        where.append("l.return_date IS NULL")
    elif status == "Overdue":
        where.append("l.return_date IS NULL AND l.due_date < CURDATE()")
    elif status == "Returned":
        where.append("l.return_date IS NOT NULL")
    if date_from:
        where.append("l.issue_date >= %s"); params.append(date_from)
    if date_to:
        where.append("l.issue_date <= %s"); params.append(date_to)
    if search:
        where.append("(b.title LIKE %s OR u.name LIKE %s)"); params += [_like(search)] * 2
    sql = (f"SELECT l.id AS loan_id, b.title, u.name AS borrower, l.issue_date, l.due_date, "
           f"l.return_date, {LOAN_STATUS_SQL} AS status FROM loans l "
           "JOIN books b ON b.id = l.book_id JOIN users u ON u.id = l.user_id")
    if where:
        sql += " WHERE " + " AND ".join(where)
    return fetch_all(sql + " ORDER BY l.issue_date DESC, l.id DESC", params)


# ---------------------------------------------------------------- reports
def dashboard_stats():
    return fetch_one(
        "SELECT (SELECT COALESCE(SUM(quantity), 0) FROM books) AS total_copies, "
        "(SELECT COALESCE(SUM(available), 0) FROM books) AS available_copies, "
        "(SELECT COUNT(*) FROM users) AS users, "
        "(SELECT COUNT(*) FROM loans WHERE return_date IS NULL) AS borrowed, "
        "(SELECT COUNT(*) FROM loans WHERE return_date IS NULL AND due_date < CURDATE()) AS overdue")


def popular_books(date_from=None, date_to=None, limit=50):
    where, params = [], []
    if date_from:
        where.append("l.issue_date >= %s"); params.append(date_from)
    if date_to:
        where.append("l.issue_date <= %s"); params.append(date_to)
    sql = ("SELECT b.id, b.title, b.author, b.category, COUNT(l.id) AS times_borrowed "
           "FROM loans l JOIN books b ON b.id = l.book_id")
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += (" GROUP BY b.id, b.title, b.author, b.category "
            "ORDER BY times_borrowed DESC, b.title LIMIT %s")
    return fetch_all(sql, params + [limit])


def overdue_loans(search="", limit=None):
    sql = ("SELECT l.id AS loan_id, u.name AS borrower, CONCAT_WS(' / ', u.email, u.phone) AS contact, "
           "b.title, l.issue_date, l.due_date, DATEDIFF(CURDATE(), l.due_date) AS days_overdue "
           "FROM loans l JOIN books b ON b.id = l.book_id JOIN users u ON u.id = l.user_id "
           "WHERE l.return_date IS NULL AND l.due_date < CURDATE()")
    params = []
    if search:
        sql += " AND (b.title LIKE %s OR u.name LIKE %s)"; params += [_like(search)] * 2
    sql += " ORDER BY l.due_date, l.id"
    if limit:
        sql += " LIMIT %s"; params.append(limit)
    return fetch_all(sql, params)


def inventory(search=""):
    sql = ("SELECT id, title, author, category, quantity, available, quantity - available AS on_loan, "
           "CASE WHEN available > 0 THEN 'Available' ELSE 'Unavailable' END AS status FROM books")
    params = []
    if search:
        sql += " WHERE title LIKE %s OR author LIKE %s OR category LIKE %s"; params = [_like(search)] * 3
    return fetch_all(sql + " ORDER BY category, title", params)
