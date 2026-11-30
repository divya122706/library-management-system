"""Borrow / Return page."""
from tkinter import messagebox, ttk

from lms import config, dao, validation
from lms.ui.widgets import (Card, DataTable, SearchBar, SearchCombo, need_selection,
                            page_header, run_guarded)


class LoansPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(32, 28))
        self.search = ""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)
        page_header(self, "Borrow / Return", "Issue books to members and process returns.")

        card = Card(self, padding=20)
        card.grid(row=1, column=0, sticky="ew", pady=(20, 18))
        card.columnconfigure((1, 3), weight=1)
        ttk.Label(card, text="Issue a book", style="CardTitle.TLabel", font=("Segoe UI", 12, "bold")).grid(
            row=0, column=0, columnspan=6, sticky="w", pady=(0, 14))
        ttk.Label(card, text="User", style="Card.TLabel").grid(row=1, column=0, padx=(0, 8))
        self.user_combo = SearchCombo(card)
        self.user_combo.grid(row=1, column=1, sticky="ew", padx=(0, 16))
        ttk.Label(card, text="Book", style="Card.TLabel").grid(row=1, column=2, padx=(0, 8))
        self.book_combo = SearchCombo(card)
        self.book_combo.grid(row=1, column=3, sticky="ew", padx=(0, 16))
        ttk.Label(card, text="Loan days", style="Card.TLabel").grid(row=1, column=4, padx=(0, 8))
        self.days = ttk.Spinbox(card, from_=1, to=365, width=5)
        self.days.grid(row=1, column=5)
        ttk.Button(card, text="Issue book", style="Accent.TButton", command=self.issue).grid(
            row=2, column=0, columnspan=6, sticky="e", pady=(12, 0))

        bar = ttk.Frame(self)
        bar.grid(row=2, column=0, sticky="ew", pady=(4, 10))
        ttk.Label(bar, text="Current loans", style="Section.TLabel").pack(side="left", padx=(0, 20))
        SearchBar(bar, self._on_search, "book / borrower").pack(side="left")
        ttk.Button(bar, text="Return selected book", command=self.return_book).pack(side="right")
        ttk.Frame(self, height=1).grid(row=3, column=0)
        self.table = DataTable(self, [("loan_id", "Loan", 60), ("title", "Book", 260),
                                      ("borrower", "Borrower", 180), ("issue_date", "Issued", 100),
                                      ("due_date", "Due", 100), ("status", "Status", 90)])
        self.table.grid(row=4, column=0, sticky="nsew")

    def _on_search(self, text):
        self.search = text
        self._load_loans()

    def refresh(self):
        ok, users = run_guarded(self, dao.active_users)
        if ok:
            self.user_combo.set_options([(f"{u['name']} (#{u['id']})", u["id"]) for u in users])
        ok, books = run_guarded(self, dao.available_books)
        if ok:
            self.book_combo.set_options(
                [(f"{b['title']} - {b['author']} ({b['available']} left) [#{b['id']}]", b["id"]) for b in books])
        self.days.set(config.LOAN_PERIOD_DAYS)
        self._load_loans()

    def _load_loans(self):
        ok, rows = run_guarded(self, dao.loan_history, "Current", None, None, self.search)
        if ok:
            self.table.load(rows, lambda r: "overdue" if r["status"] == "Overdue" else None)

    def issue(self):
        def do_issue():
            user_id, book_id = self.user_combo.selected_id(), self.book_combo.selected_id()
            if user_id is None:
                raise validation.ValidationError("Choose a registered, active user from the list.")
            if book_id is None:
                raise validation.ValidationError("Choose an available book from the list.")
            days = validation.parse_int(self.days.get(), "Loan days", 1, 365)
            return dao.issue_book(book_id, user_id, days)
        ok, due = run_guarded(self, do_issue)
        if ok:
            messagebox.showinfo("Book issued", f"Book issued. Due date: {due}.", parent=self)
            self.refresh()

    def return_book(self):
        row = self.table.selected()
        if not need_selection(self, row, "loan"):
            return
        if messagebox.askyesno("Return book", f"Mark '{row['title']}' as returned by {row['borrower']}?",
                               parent=self):
            ok, _ = run_guarded(self, dao.return_loan, row["loan_id"])
            if ok:
                messagebox.showinfo("Book returned", "The book has been returned.", parent=self)
                self.refresh()
