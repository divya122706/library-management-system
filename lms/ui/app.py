"""Main window: login -> sidebar navigation -> pages."""
import tkinter as tk
from tkinter import messagebox, ttk

from lms.ui import theme
from lms.ui.books import BooksPage
from lms.ui.dashboard import DashboardPage
from lms.ui.loans import LoansPage
from lms.ui.login import LoginPage
from lms.ui.reports import ReportsPage
from lms.ui.theme import apply_theme
from lms.ui.users import UsersPage

NAV = [("Dashboard", "\u2302", DashboardPage), ("Books", "\u25a4", BooksPage),
       ("Users", "\u263a", UsersPage), ("Borrow / Return", "\u21c4", LoansPage),
       ("Reports", "\u25a5", ReportsPage)]
HOVER_BG = "#1B1B1F"


class NavItem(tk.Frame):
    """Sidebar entry with an accent bar on the left when active."""

    def __init__(self, parent, icon, text, command, danger=False):
        super().__init__(parent, bg=theme.SIDEBAR, cursor="hand2")
        self.active, self.danger = False, danger
        self.bar = tk.Frame(self, width=3, bg=theme.SIDEBAR)
        self.bar.pack(side="left", fill="y")
        self.icon = tk.Label(self, text=icon, font=(theme.ICON_FONT, 12), width=2)
        self.icon.pack(side="left", padx=(16, 6), pady=11)
        self.label = tk.Label(self, text=text, font=(theme.FONT, 10), anchor="w")
        self.label.pack(side="left", fill="x", expand=True)
        for widget in (self, self.icon, self.label):
            widget.bind("<Enter>", lambda _e: self._paint(True))
            widget.bind("<Leave>", lambda _e: self._paint(False))
            widget.bind("<Button-1>", lambda _e: command())
        self._paint(False)

    def set_active(self, active):
        self.active = active
        self._paint(False)

    def _paint(self, hover):
        bg = theme.NAV_ACTIVE if self.active else HOVER_BG if hover else theme.SIDEBAR
        fg = theme.TEXT if (self.active or hover) else theme.MUTED
        if self.danger and hover:
            fg = theme.DANGER
        icon_fg = theme.ACCENT if self.active else fg
        self.configure(bg=bg)
        self.bar.configure(bg=theme.ACCENT if self.active else bg)
        self.icon.configure(bg=bg, fg=icon_fg)
        self.label.configure(bg=bg, fg=fg, font=(theme.FONT, 10, "bold" if self.active else "normal"))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Library Management System")
        self.geometry("1240x760")
        self.minsize(1000, 640)
        apply_theme(self)
        self.update_idletasks()
        theme.dark_titlebar(self)
        self.admin = self.login = self.main = None
        self.show_login()

    # ------------------------------------------------------------ login/logout
    def show_login(self):
        self.login = LoginPage(self, self.on_login)
        self.login.pack(fill="both", expand=True)

    def on_login(self, admin):
        self.admin = admin
        self.login.destroy()
        self.build_main()

    def logout(self):
        if messagebox.askyesno("Log out", "Log out of the Library Management System?", parent=self):
            self.main.destroy()
            self.admin = None
            self.show_login()

    # -------------------------------------------------------------- main layout
    def build_main(self):
        self.main = tk.Frame(self, bg=theme.BG)
        self.main.pack(fill="both", expand=True)
        self.main.columnconfigure(1, weight=1)
        self.main.rowconfigure(0, weight=1)

        sidebar = tk.Frame(self.main, bg=theme.SIDEBAR, width=236)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.pack_propagate(False)
        tk.Frame(self.main, width=1, bg=theme.BORDER).grid(row=0, column=0, sticky="nse")

        brand = tk.Frame(sidebar, bg=theme.SIDEBAR)
        brand.pack(fill="x", padx=18, pady=(26, 26))
        logo = tk.Canvas(brand, width=38, height=38, bg=theme.SIDEBAR, highlightthickness=0)
        logo.create_oval(1, 1, 37, 37, fill=theme.PRIMARY, outline="")
        logo.create_text(19, 20, text="L", fill="white", font=(theme.FONT, 14, "bold"))
        logo.pack(side="left")
        names = tk.Frame(brand, bg=theme.SIDEBAR)
        names.pack(side="left", padx=12)
        tk.Label(names, text="Library", font=(theme.FONT, 13, "bold"), fg=theme.TEXT, bg=theme.SIDEBAR).pack(anchor="w")
        tk.Label(names, text="Management System", font=(theme.FONT, 8), fg=theme.MUTED, bg=theme.SIDEBAR).pack(anchor="w")

        content = tk.Frame(self.main, bg=theme.BG)
        content.grid(row=0, column=1, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)

        self.pages, self.nav_items = {}, {}
        for name, icon, page_cls in NAV:
            page = page_cls(content, self)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[name] = page
            item = NavItem(sidebar, icon, name, lambda n=name: self.show(n))
            item.pack(fill="x", pady=1)
            self.nav_items[name] = item

        NavItem(sidebar, "\u238b", "Logout", self.logout, danger=True).pack(side="bottom", fill="x", pady=(0, 14))
        tk.Frame(sidebar, height=1, bg=theme.BORDER).pack(side="bottom", fill="x", padx=18)
        user = tk.Frame(sidebar, bg=theme.SIDEBAR)
        user.pack(side="bottom", fill="x", padx=18, pady=14)
        initial = self.admin["username"][:1].upper()
        avatar = tk.Canvas(user, width=34, height=34, bg=theme.SIDEBAR, highlightthickness=0)
        avatar.create_oval(1, 1, 33, 33, fill=theme.FIELD, outline=theme.BORDER)
        avatar.create_text(17, 18, text=initial, fill=theme.ACCENT, font=(theme.FONT, 11, "bold"))
        avatar.pack(side="left")
        who = tk.Frame(user, bg=theme.SIDEBAR)
        who.pack(side="left", padx=10)
        tk.Label(who, text=self.admin["username"], font=(theme.FONT, 10, "bold"), fg=theme.TEXT, bg=theme.SIDEBAR).pack(anchor="w")
        tk.Label(who, text="Administrator", font=(theme.FONT, 8), fg=theme.MUTED, bg=theme.SIDEBAR).pack(anchor="w")
        self.show("Dashboard")

    def show(self, name):
        for key, item in self.nav_items.items():
            item.set_active(key == name)
        self.pages[name].tkraise()
        self.pages[name].refresh()
