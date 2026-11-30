"""Reports page: choose a report, filter it, view it in a table and export to CSV."""
import csv
import re
import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

from lms import dao
from lms.ui.widgets import DataTable, fmt, page_header, run_guarded
from lms.validation import ValidationError, parse_date

REPORTS = {
    "Popular books": dict(
        columns=[("title", "Title", 280), ("author", "Author", 180), ("category", "Category", 130),
                 ("times_borrowed", "Times borrowed", 120)],
        filters={"from", "to"},
        fetch=lambda f: dao.popular_books(f["from"], f["to"])),
    "Overdue loans": dict(
        columns=[("loan_id", "Loan", 60), ("borrower", "Borrower", 160), ("contact", "Contact", 220),
                 ("title", "Book", 240), ("issue_date", "Issued", 90), ("due_date", "Due", 90),
                 ("days_overdue", "Days overdue", 100)],
        filters={"search"},
        fetch=lambda f: dao.overdue_loans(f["search"])),
    "Inventory status": dict(
        columns=[("id", "ID", 50), ("title", "Title", 260), ("author", "Author", 160),
                 ("category", "Category", 110), ("quantity", "Total", 70), ("available", "Available", 80),
                 ("on_loan", "On loan", 70), ("status", "Status", 90)],
        filters={"search"},
        fetch=lambda f: dao.inventory(f["search"])),
    "Loans & borrowing history": dict(
        columns=[("loan_id", "Loan", 60), ("title", "Book", 260), ("borrower", "Borrower", 170),
                 ("issue_date", "Issued", 90), ("due_date", "Due", 90), ("return_date", "Returned", 90),
                 ("status", "Status", 80)],
        filters={"status", "from", "to", "search"},
        fetch=lambda f: dao.loan_history(f["status"], f["from"], f["to"], f["search"])),
}


def _csv_safe(text):
    """Stop spreadsheet apps from interpreting text as a formula."""
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


class ReportsPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(32, 28))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        page_header(self, "Reports", "Pick a report, filter it, and export the results to CSV.")

        bar = ttk.Frame(self)
        bar.grid(row=1, column=0, sticky="ew", pady=(20, 10))
        self.report_var = tk.StringVar(value=next(iter(REPORTS)))
        combo = ttk.Combobox(bar, textvariable=self.report_var, values=list(REPORTS), state="readonly", width=26)
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>", lambda _e: self._report_changed())
        ttk.Button(bar, text="Export CSV", command=self.export_csv).pack(side="right")
        ttk.Button(bar, text="Run report", style="Accent.TButton", command=self.run).pack(side="right", padx=8)

        flt = ttk.Frame(self)
        flt.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        self.from_var, self.to_var = tk.StringVar(), tk.StringVar()
        self.status_var, self.search_var = tk.StringVar(value="All"), tk.StringVar()
        self._filter_widgets = {}
        specs = [("from", "From (YYYY-MM-DD)", ttk.Entry(flt, textvariable=self.from_var, width=12)),
                 ("to", "To (YYYY-MM-DD)", ttk.Entry(flt, textvariable=self.to_var, width=12)),
                 ("status", "Status", ttk.Combobox(flt, textvariable=self.status_var, state="readonly", width=10,
                                                   values=["All", "Current", "Overdue", "Returned"])),
                 ("search", "Search", ttk.Entry(flt, textvariable=self.search_var, width=22))]
        for col, (name, label, widget) in enumerate(specs):
            lbl = ttk.Label(flt, text=label)
            lbl.grid(row=0, column=col * 2, padx=(0, 4), sticky="w")
            widget.grid(row=0, column=col * 2 + 1, padx=(0, 16))
            widget.bind("<Return>", lambda _e: self.run())
            self._filter_widgets[name] = (lbl, widget)

        self.table = DataTable(self, REPORTS[self.report_var.get()]["columns"])
        self.table.grid(row=3, column=0, sticky="nsew")
        self.summary = ttk.Label(self, text="", style="Muted.TLabel")
        self.summary.grid(row=4, column=0, sticky="w", pady=(8, 0))
        self._rows = []
        self._apply_filter_visibility()

    def _apply_filter_visibility(self):
        used = REPORTS[self.report_var.get()]["filters"]
        for name, (lbl, widget) in self._filter_widgets.items():
            for w in (lbl, widget):
                w.grid() if name in used else w.grid_remove()

    def _report_changed(self):
        self._apply_filter_visibility()
        self.table.set_columns(REPORTS[self.report_var.get()]["columns"])
        self.run()

    def refresh(self):
        self.run()

    def _fetch(self):
        d_from, d_to = parse_date(self.from_var.get(), "From date"), parse_date(self.to_var.get(), "To date")
        if d_from and d_to and d_from > d_to:
            raise ValidationError("The 'From' date must be on or before the 'To' date.")
        filters = {"from": d_from, "to": d_to, "status": self.status_var.get(),
                   "search": self.search_var.get().strip()}
        return REPORTS[self.report_var.get()]["fetch"](filters)

    def run(self):
        ok, rows = run_guarded(self, self._fetch)
        if not ok:
            return
        self._rows = rows
        self.table.load(rows, lambda r: "overdue" if r.get("status") == "Overdue" else None)
        text = f"{len(rows)} row(s)"
        if self.report_var.get() == "Inventory status" and rows:
            text += (f"  |  total copies: {sum(r['quantity'] for r in rows)}, "
                     f"available: {sum(r['available'] for r in rows)}")
        self.summary.config(text=text)

    def export_csv(self):
        if not self._rows:
            messagebox.showinfo("Nothing to export", "Run a report that returns at least one row first.",
                                parent=self)
            return
        name = re.sub(r"\W+", "_", self.report_var.get()).strip("_").lower()
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv", initialfile=f"{name}_{date.today()}.csv",
            filetypes=[("CSV files", "*.csv")])
        if not path:
            return
        columns = REPORTS[self.report_var.get()]["columns"]
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as handle:  # utf-8-sig: Excel-friendly
                writer = csv.writer(handle)
                writer.writerow([c[1] for c in columns])
                for row in self._rows:
                    writer.writerow([_csv_safe(fmt(row.get(c[0]))) for c in columns])
        except OSError as exc:
            messagebox.showerror("Export failed", f"Could not write the file:\n{exc}", parent=self)
            return
        messagebox.showinfo("Export complete", f"Saved {len(self._rows)} row(s) to:\n{path}", parent=self)
