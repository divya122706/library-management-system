"""Reusable widgets and helpers used by all pages."""
import tkinter as tk
from tkinter import messagebox, ttk

from lms.database import BusinessError, DatabaseError
from lms.ui import theme
from lms.validation import ValidationError


def fmt(value):
    return "" if value is None else str(value)


def run_guarded(parent, func, *args, **kwargs):
    """Call func and show a friendly dialog for expected errors. Returns (ok, result)."""
    try:
        return True, func(*args, **kwargs)
    except ValidationError as exc:
        messagebox.showwarning("Check your input", str(exc), parent=parent)
    except BusinessError as exc:
        messagebox.showwarning("Action not allowed", str(exc), parent=parent)
    except DatabaseError as exc:
        messagebox.showerror("Database error", str(exc), parent=parent)
    return False, None


def need_selection(parent, row, what):
    if row is None:
        messagebox.showinfo("Nothing selected", f"Please select a {what} in the table first.", parent=parent)
    return row is not None


def page_header(page, title, subtitle=""):
    """Title (+ optional muted subtitle) in row 0 of a page."""
    box = ttk.Frame(page)
    box.grid(row=0, column=0, sticky="w")
    ttk.Label(box, text=title, style="Title.TLabel").pack(anchor="w")
    if subtitle:
        ttk.Label(box, text=subtitle, style="Muted.TLabel").pack(anchor="w", pady=(2, 0))


class Card(tk.Frame):
    """Elevated surface with a thin border. Put child widgets directly inside it."""

    def __init__(self, parent, padding=16):
        super().__init__(parent, bg=theme.SURFACE, highlightbackground=theme.BORDER,
                         highlightcolor=theme.BORDER, highlightthickness=1, padx=padding, pady=padding)


class SearchBar(ttk.Frame):
    """Entry that calls on_search(text) 300 ms after the user stops typing."""

    def __init__(self, parent, on_search, label="Search"):
        super().__init__(parent)
        self._on_search, self._job = on_search, None
        ttk.Label(self, text="\u2315", font=(theme.ICON_FONT, 13), style="Muted.TLabel").pack(side="left", padx=(0, 8))
        self.var = tk.StringVar()
        entry = ttk.Entry(self, textvariable=self.var, width=34)
        entry.pack(side="left")
        entry.bind("<KeyRelease>", self._schedule)
        ttk.Button(self, text="Clear", style="Ghost.TButton", command=self.clear).pack(side="left", padx=4)
        ttk.Label(self, text=label, style="Muted.TLabel").pack(side="left", padx=(8, 0))

    def _schedule(self, _event=None):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(300, lambda: self._on_search(self.var.get().strip()))

    def clear(self):
        self.var.set("")
        self._on_search("")


class DataTable(tk.Frame):
    """Bordered ttk.Treeview with scrollbars, striped rows, click-to-sort headings and an empty state."""

    def __init__(self, parent, columns, height=10):
        super().__init__(parent, bg=theme.SURFACE, highlightbackground=theme.BORDER,
                         highlightcolor=theme.BORDER, highlightthickness=1)
        self.tree = ttk.Treeview(self, show="headings", height=height, selectmode="browse")
        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.tree.tag_configure("odd", background="#1B1B1F")
        self.tree.tag_configure("overdue", foreground=theme.DANGER)
        self._empty = ttk.Label(self.tree, text="No records found.", style="Empty.TLabel")
        self._rows, self._descending = {}, {}
        self.set_columns(columns)

    def set_columns(self, columns):
        """columns: list of (key, heading, width)."""
        self.columns = columns
        self.tree.configure(columns=[c[0] for c in columns])
        for key, heading, width in columns:
            self.tree.heading(key, text=heading.upper(), command=lambda k=key: self.sort_by(k))
            self.tree.column(key, width=width, minwidth=60, anchor="w", stretch=True)
        self.load([])

    def load(self, rows, tag_fn=None):
        self.tree.delete(*self.tree.get_children())
        self._rows = {}
        for index, row in enumerate(rows):
            tags = ["odd"] if index % 2 else []
            if tag_fn and tag_fn(row):
                tags.append(tag_fn(row))
            iid = self.tree.insert("", "end", values=[fmt(row.get(c[0])) for c in self.columns], tags=tags)
            self._rows[iid] = row
        if rows:
            self._empty.place_forget()
        else:
            self._empty.place(relx=0.5, rely=0.5, anchor="center")

    def selected(self):
        sel = self.tree.selection()
        return self._rows.get(sel[0]) if sel else None

    def rows(self):
        return [self._rows[i] for i in self.tree.get_children("")]

    def on_double_click(self, callback):
        self.tree.bind("<Double-1>", lambda _e: callback() if self.selected() else None)

    def sort_by(self, key):
        def sort_key(iid):
            text = self.tree.set(iid, key)
            try:
                return (0, float(text), "")
            except ValueError:
                return (1, 0.0, text.lower())
        desc = self._descending[key] = not self._descending.get(key, True)
        for index, iid in enumerate(sorted(self.tree.get_children(""), key=sort_key, reverse=desc)):
            self.tree.move(iid, "", index)
            self.tree.item(iid, tags=self._restripe(iid, index))

    def _restripe(self, iid, index):
        tags = [t for t in self.tree.item(iid, "tags") if t != "odd"]
        return tuple(tags + (["odd"] if index % 2 else []))


class SearchCombo(ttk.Combobox):
    """Combobox you can type into to filter its options; maps the chosen label back to an id."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._choices = []
        self.bind("<KeyRelease>", self._filter)

    def set_options(self, options):
        """options: list of (label, id)."""
        self._choices = list(options)
        self["values"] = [label for label, _ in self._choices]
        self.set("")

    def _filter(self, event):
        if event.keysym in ("Up", "Down", "Return", "Tab", "Escape"):
            return
        text = self.get().lower()
        self["values"] = [label for label, _ in self._choices if text in label.lower()]

    def selected_id(self):
        text = self.get()
        return next((i for label, i in self._choices if label == text), None)


class FormDialog(tk.Toplevel):
    """Modal form. fields: dicts with key, label, kind ('entry' | 'combo' | 'check'), values."""

    def __init__(self, parent, title, fields, on_submit, initial=None, submit_text="Save"):
        super().__init__(parent, bg=theme.BG)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self._on_submit, self._vars, initial = on_submit, {}, initial or {}
        body = ttk.Frame(self, padding=(30, 26))
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=title, style="Section.TLabel").grid(row=0, column=0, columnspan=2,
                                                                  sticky="w", pady=(0, 14))
        first = None
        for r, field in enumerate(fields, start=1):
            ttk.Label(body, text=field["label"], style="Muted.TLabel").grid(
                row=r, column=0, sticky="w", pady=7, padx=(0, 18))
            kind = field.get("kind", "entry")
            if kind == "check":
                var = tk.BooleanVar(value=bool(initial.get(field["key"], True)))
                widget = ttk.Checkbutton(body, variable=var)
            else:
                var = tk.StringVar(value=fmt(initial.get(field["key"], "")))
                if kind == "combo":
                    widget = ttk.Combobox(body, textvariable=var, values=field.get("values", []), width=34)
                else:
                    widget = ttk.Entry(body, textvariable=var, width=37)
            widget.grid(row=r, column=1, sticky="ew", pady=7)
            self._vars[field["key"]] = var
            first = first or widget
        buttons = ttk.Frame(body)
        buttons.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="e", pady=(20, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(buttons, text=submit_text, style="Accent.TButton",
                   command=self._submit).pack(side="right", padx=10)
        self.bind("<Return>", lambda _e: self._submit())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.update_idletasks()
        theme.dark_titlebar(self)
        top = parent.winfo_toplevel()
        x = top.winfo_rootx() + (top.winfo_width() - self.winfo_width()) // 2
        y = top.winfo_rooty() + (top.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.wait_visibility()
        self.grab_set()
        first.focus_set()

    def _submit(self):
        values = {k: (v.get() if isinstance(v, tk.BooleanVar) else v.get().strip())
                  for k, v in self._vars.items()}
        ok, _ = run_guarded(self, self._on_submit, values)
        if ok:
            self.destroy()
