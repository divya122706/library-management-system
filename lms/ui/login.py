"""Admin login screen: brand panel on the left, sign-in card on the right."""
import tkinter as tk
from tkinter import ttk

from lms import dao
from lms.database import DatabaseError, check_connection
from lms.security import verify_password
from lms.ui import theme
from lms.ui.widgets import Card, run_guarded

FEATURES = ["Track every borrow and return", "Spot overdue loans instantly",
            "Search and manage your catalog", "Export reports to CSV"]


class LoginPage(tk.Frame):
    def __init__(self, parent, on_success):
        super().__init__(parent, bg=theme.BG)
        self.on_success = on_success
        self.columnconfigure(0, weight=1, uniform="half")
        self.columnconfigure(1, weight=1, uniform="half")
        self.rowconfigure(0, weight=1)
        self._build_brand_panel()
        self._build_form()
        self.after(100, self.check_database)

    def _build_brand_panel(self):
        panel = tk.Frame(self, bg=theme.SIDEBAR)
        panel.grid(row=0, column=0, sticky="nsew")
        inner = tk.Frame(panel, bg=theme.SIDEBAR)
        inner.place(relx=0.5, rely=0.5, anchor="center")
        logo = tk.Canvas(inner, width=60, height=60, bg=theme.SIDEBAR, highlightthickness=0)
        logo.create_oval(2, 2, 58, 58, fill=theme.PRIMARY, outline="")
        logo.create_text(30, 31, text="L", fill="white", font=(theme.FONT, 24, "bold"))
        logo.pack(anchor="w")
        tk.Label(inner, text="Library\nManagement", font=(theme.FONT, 32, "bold"), fg=theme.TEXT,
                 bg=theme.SIDEBAR, justify="left").pack(anchor="w", pady=(20, 6))
        tk.Label(inner, text="Books, members and loans, managed in one place.", font=(theme.FONT, 11),
                 fg=theme.MUTED, bg=theme.SIDEBAR).pack(anchor="w", pady=(0, 24))
        for text in FEATURES:
            row = tk.Frame(inner, bg=theme.SIDEBAR)
            row.pack(anchor="w", pady=4)
            tk.Label(row, text="\u2713", font=(theme.ICON_FONT, 11, "bold"), fg=theme.ACCENT,
                     bg=theme.SIDEBAR).pack(side="left", padx=(0, 10))
            tk.Label(row, text=text, font=(theme.FONT, 10), fg=theme.TEXT, bg=theme.SIDEBAR).pack(side="left")

    def _build_form(self):
        side = tk.Frame(self, bg=theme.BG)
        side.grid(row=0, column=1, sticky="nsew")
        side.columnconfigure(0, weight=1)
        side.rowconfigure(0, weight=1)
        card = Card(side, padding=38)
        card.grid(row=0, column=0)
        ttk.Label(card, text="Welcome back", style="CardTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(card, text="Sign in with your staff account", style="Card.TLabel").grid(
            row=1, column=0, sticky="w", pady=(2, 22))
        self.username, self.password = tk.StringVar(), tk.StringVar()
        ttk.Label(card, text="Username", style="Card.TLabel").grid(row=2, column=0, sticky="w")
        self.user_entry = ttk.Entry(card, textvariable=self.username, width=34)
        self.user_entry.grid(row=3, column=0, sticky="ew", pady=(4, 14))
        ttk.Label(card, text="Password", style="Card.TLabel").grid(row=4, column=0, sticky="w")
        pw_entry = ttk.Entry(card, textvariable=self.password, show="\u2022", width=34)
        pw_entry.grid(row=5, column=0, sticky="ew", pady=(4, 6))
        self.status = ttk.Label(card, text="", style="CardError.TLabel", wraplength=330, justify="left")
        self.status.grid(row=6, column=0, sticky="w", pady=(6, 0))
        ttk.Button(card, text="Sign in", style="Accent.TButton", command=self.sign_in).grid(
            row=7, column=0, sticky="ew", pady=(18, 0))
        self.user_entry.bind("<Return>", lambda _e: pw_entry.focus_set())
        pw_entry.bind("<Return>", lambda _e: self.sign_in())
        self.user_entry.focus_set()

    def check_database(self):
        """Show a clear message up front if MySQL is unreachable or not set up."""
        try:
            check_connection()
            if dao.admin_count() == 0:
                self.status.config(text="No admin account exists yet. Run:  python setup_db.py")
        except DatabaseError as exc:
            self.status.config(text=str(exc))

    def sign_in(self):
        username, password = self.username.get().strip(), self.password.get()
        if not username or not password:
            self.status.config(text="Enter both username and password.")
            return
        ok, admin = run_guarded(self, dao.get_admin, username)
        if not ok:
            return
        # Same message for unknown user and wrong password, so usernames can't be probed.
        if admin is None or not verify_password(password, admin["password_hash"]):
            self.status.config(text="Invalid username or password.")
            self.password.set("")
            return
        self.on_success(admin)
