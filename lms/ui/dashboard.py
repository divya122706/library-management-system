"""Dashboard: greeting, colour-coded summary cards, shelf availability and overdue loans."""
import tkinter as tk
from datetime import datetime
from tkinter import ttk

from lms import dao
from lms.ui import theme
from lms.ui.widgets import Card, DataTable, page_header, run_guarded

STATS = [("total_copies", "Total book copies", theme.ACCENT),
         ("available_copies", "Available copies", theme.SUCCESS),
         ("users", "Registered users", theme.PRIMARY),
         ("borrowed", "Currently borrowed", theme.WARNING),
         ("overdue", "Overdue loans", theme.DANGER)]


def _greeting():
    hour = datetime.now().hour
    return "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"


class DashboardPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(32, 28))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)
        page_header(self, "Dashboard", f"{_greeting()}, {app.admin['username']}. Here is the library at a glance.")

        cards = ttk.Frame(self)
        cards.grid(row=1, column=0, sticky="ew", pady=(22, 14))
        self.values = {}
        for col, (key, label, color) in enumerate(STATS):
            cards.columnconfigure(col, weight=1, uniform="stat")
            card = Card(cards, padding=0)
            card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 12, 0))
            tk.Frame(card, height=3, bg=color).pack(fill="x")  # colour strip
            body = tk.Frame(card, bg=theme.SURFACE)
            body.pack(fill="x", padx=18, pady=(14, 16))
            self.values[key] = ttk.Label(body, text="-", style="CardValue.TLabel")
            self.values[key].pack(anchor="w")
            ttk.Label(body, text=label, style="Card.TLabel").pack(anchor="w", pady=(2, 0))

        shelf = Card(self, padding=16)
        shelf.grid(row=2, column=0, sticky="ew", pady=(0, 22))
        shelf.columnconfigure(0, weight=1)
        ttk.Label(shelf, text="Copies on the shelf", style="CardTitle.TLabel",
                  font=(theme.FONT, 11, "bold")).grid(row=0, column=0, sticky="w")
        self.shelf_text = ttk.Label(shelf, text="", style="Card.TLabel")
        self.shelf_text.grid(row=0, column=1, sticky="e")
        self.shelf_bar = ttk.Progressbar(shelf, style="Accent.Horizontal.TProgressbar", maximum=100)
        self.shelf_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))

        head = ttk.Frame(self)
        head.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        ttk.Label(head, text="Overdue loans", style="Section.TLabel").pack(side="left")
        ttk.Label(head, text="oldest first", style="Muted.TLabel").pack(side="left", padx=10)
        ttk.Button(head, text="Refresh", command=self.refresh).pack(side="right")
        self.table = DataTable(self, [("loan_id", "Loan", 60), ("borrower", "Borrower", 160),
                                      ("contact", "Contact", 220), ("title", "Book", 240),
                                      ("due_date", "Due date", 100), ("days_overdue", "Days overdue", 110)])
        self.table.grid(row=4, column=0, sticky="nsew")

    def refresh(self):
        ok, stats = run_guarded(self, dao.dashboard_stats)
        if ok:
            for key, label in self.values.items():
                label.config(text=str(stats[key]))
            total, free = int(stats["total_copies"]), int(stats["available_copies"])
            pct = round(100 * free / total) if total else 0
            self.shelf_bar["value"] = pct
            self.shelf_text.config(text=f"{free} of {total} available  ({pct}%)")
        ok, rows = run_guarded(self, dao.overdue_loans, "", 15)
        if ok:
            self.table.load(rows, lambda _r: "overdue")
