"""Users page: register, edit (including active/inactive), search and view loan history."""
import tkinter as tk
from tkinter import ttk

from lms import dao, validation
from lms.ui import theme
from lms.ui.widgets import (DataTable, FormDialog, SearchBar, need_selection,
                            page_header, run_guarded)

FIELDS = [{"key": "name", "label": "Full name"}, {"key": "email", "label": "Email"},
          {"key": "phone", "label": "Phone"}, {"key": "is_active", "label": "Active", "kind": "check"}]


class UsersPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(32, 28))
        self.search = ""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        page_header(self, "Users", "Register members and review what they have borrowed.")
        bar = ttk.Frame(self)
        bar.grid(row=1, column=0, sticky="ew", pady=(20, 14))
        SearchBar(bar, self._on_search, "name / email / phone").pack(side="left")
        ttk.Button(bar, text="View borrowed books", command=self.view_loans).pack(side="right", padx=(6, 0))
        ttk.Button(bar, text="Edit", command=self.edit_user).pack(side="right", padx=(6, 0))
        ttk.Button(bar, text="Register user", style="Accent.TButton", command=self.add_user).pack(side="right")
        self.table = DataTable(self, [("id", "ID", 60), ("name", "Name", 200), ("email", "Email", 230),
                                      ("phone", "Phone", 130), ("registered_on", "Registered", 100),
                                      ("status", "Status", 80)])
        self.table.grid(row=2, column=0, sticky="nsew")
        self.table.on_double_click(self.edit_user)

    def _on_search(self, text):
        self.search = text
        self.refresh()

    def refresh(self):
        ok, rows = run_guarded(self, dao.list_users, self.search)
        if ok:
            self.table.load(rows)

    def add_user(self):
        def save(values):
            dao.add_user(**validation.validate_user(values))
            self.refresh()
        FormDialog(self, "Register user", FIELDS, save, submit_text="Register")

    def edit_user(self):
        row = self.table.selected()
        if not need_selection(self, row, "user"):
            return

        def save(values):
            dao.update_user(row["id"], **validation.validate_user(values))
            self.refresh()
        FormDialog(self, f"Edit user #{row['id']}", FIELDS, save, initial=row)

    def view_loans(self):
        row = self.table.selected()
        if not need_selection(self, row, "user"):
            return
        win = tk.Toplevel(self)
        win.title(f"Borrowed books - {row['name']}")
        win.geometry("820x420")
        win.transient(self.winfo_toplevel())
        win.configure(bg=theme.BG)
        theme.dark_titlebar(win)
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)
        ttk.Label(frame, text=f"{row['name']} - current and past loans",
                  style="Section.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 10))
        table = DataTable(frame, [("title", "Book", 240), ("author", "Author", 150),
                                  ("issue_date", "Issued", 90), ("due_date", "Due", 90),
                                  ("return_date", "Returned", 90), ("status", "Status", 80)])
        table.grid(row=1, column=0, sticky="nsew")
        ok, loans = run_guarded(self, dao.user_loans, row["id"])
        if ok:
            table.load(loans, lambda r: "overdue" if r["status"] == "Overdue" else None)
