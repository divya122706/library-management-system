"""Dark theme: colours and ttk styles shared by every screen."""
from tkinter import ttk

# Surfaces
BG, SIDEBAR, SURFACE, FIELD = "#0F0F0F", "#121214", "#18181B", "#202024"
BORDER, HOVER, SELECT, NAV_ACTIVE = "#27272A", "#27272A", "#1E3A52", "#1C2530"
# Text
TEXT, MUTED = "#F8FAFC", "#94A3B8"
# Accents
ACCENT, PRIMARY, PRIMARY_DARK = "#38BDF8", "#6366F1", "#4F46E5"
SUCCESS, WARNING, DANGER = "#34D399", "#FBBF24", "#F87171"
FONT = "Segoe UI"  # Tk falls back to a default font if missing
ICON_FONT = "Segoe UI Symbol"


def dark_titlebar(window):
    """Use the dark title bar on Windows 10/11 (silently ignored elsewhere)."""
    try:
        import ctypes
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
    except Exception:
        pass


def apply_theme(root):
    s = ttk.Style(root)
    s.theme_use("clam")  # 'clam' honours custom colours on every OS
    root.configure(bg=BG)
    # Drop-down lists of comboboxes are plain Tk widgets
    root.option_add("*TCombobox*Listbox.background", FIELD)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", PRIMARY)
    root.option_add("*TCombobox*Listbox.selectForeground", "white")
    root.option_add("*TCombobox*Listbox.font", (FONT, 10))

    s.configure(".", font=(FONT, 10), background=BG, foreground=TEXT, bordercolor=BORDER,
                lightcolor=BORDER, darkcolor=BORDER, troughcolor=FIELD, focuscolor=BG)
    s.configure("TFrame", background=BG)

    # Labels
    s.configure("TLabel", background=BG, foreground=TEXT)
    s.configure("Title.TLabel", font=(FONT, 22, "bold"))
    s.configure("Section.TLabel", font=(FONT, 12, "bold"))
    s.configure("Muted.TLabel", foreground=MUTED)
    s.configure("Empty.TLabel", background=SURFACE, foreground=MUTED)
    s.configure("Card.TLabel", background=SURFACE, foreground=MUTED)
    s.configure("CardTitle.TLabel", background=SURFACE, foreground=TEXT, font=(FONT, 16, "bold"))
    s.configure("CardValue.TLabel", background=SURFACE, foreground=TEXT, font=(FONT, 26, "bold"))
    s.configure("CardError.TLabel", background=SURFACE, foreground=DANGER)

    # Buttons
    s.configure("TButton", background=HOVER, foreground=TEXT, borderwidth=1, relief="flat",
                padding=(14, 8))
    s.map("TButton", background=[("active", "#3F3F46"), ("pressed", "#3F3F46")])
    s.configure("Accent.TButton", background=PRIMARY, foreground="white", bordercolor=PRIMARY,
                lightcolor=PRIMARY, darkcolor=PRIMARY, font=(FONT, 10, "bold"))
    s.map("Accent.TButton", background=[("active", PRIMARY_DARK), ("pressed", PRIMARY_DARK)],
          bordercolor=[("active", PRIMARY_DARK)])
    s.configure("Danger.TButton", background="#3B1D20", foreground=DANGER, bordercolor="#4A2226")
    s.map("Danger.TButton", background=[("active", "#4A2226")])
    s.configure("Ghost.TButton", background=BG, foreground=MUTED, bordercolor=BG, padding=(10, 8))
    s.map("Ghost.TButton", foreground=[("active", TEXT)], background=[("active", HOVER)])

    # Inputs
    field = dict(fieldbackground=FIELD, background=FIELD, foreground=TEXT, insertcolor=TEXT,
                 bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, padding=7, arrowcolor=MUTED)
    focus = dict(bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)],
                 darkcolor=[("focus", ACCENT)])
    for name in ("TEntry", "TSpinbox", "TCombobox"):
        s.configure(name, **field)
        s.map(name, **focus)
    s.map("TCombobox", fieldbackground=[("readonly", FIELD)], foreground=[("readonly", TEXT)],
          selectbackground=[("readonly", FIELD)], selectforeground=[("readonly", TEXT)],
          background=[("active", HOVER)], **focus)
    s.configure("TCheckbutton", background=BG, foreground=TEXT, indicatorcolor=FIELD,
                indicatorbackground=FIELD, upperbordercolor=BORDER, lowerbordercolor=BORDER)
    s.map("TCheckbutton", indicatorcolor=[("selected", PRIMARY)], background=[("active", BG)])

    # Tables
    s.configure("Treeview", background=SURFACE, fieldbackground=SURFACE, foreground=TEXT,
                rowheight=36, borderwidth=0, relief="flat")
    s.map("Treeview", background=[("selected", SELECT)], foreground=[("selected", TEXT)])
    s.configure("Treeview.Heading", background=FIELD, foreground=MUTED, font=(FONT, 9, "bold"),
                relief="flat", borderwidth=0, padding=(10, 9))
    s.map("Treeview.Heading", background=[("active", HOVER)], foreground=[("active", TEXT)])
    s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])  # no inner border

    # Scrollbars, progress bar
    for orient in ("Vertical", "Horizontal"):
        s.configure(f"{orient}.TScrollbar", background=BORDER, troughcolor=SURFACE, bordercolor=SURFACE,
                    arrowcolor=MUTED, lightcolor=BORDER, darkcolor=BORDER, gripcount=0)
        s.map(f"{orient}.TScrollbar", background=[("active", "#3F3F46")])
    s.configure("Accent.Horizontal.TProgressbar", background=ACCENT, troughcolor=FIELD,
                bordercolor=FIELD, lightcolor=ACCENT, darkcolor=ACCENT, thickness=8)
