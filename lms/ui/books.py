"""Books page: search, add, edit, delete."""
from tkinter import messagebox, ttk

from lms import dao, validation
from lms.ui.widgets import (DataTable, FormDialog, SearchBar, need_selection,
                            page_header, run_guarded)

FIELDS = [{"key": "title", "label": "Title"}, {"key": "author", "label": "Author"},
          {"key": "category", "label": "Category"}, {"key": "quantity", "label": "Quantity (copies)"}]


class BooksPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(32, 28))
        self.search = ""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        page_header(self, "Books", "Manage the catalog: search, add, edit and remove titles.")
        bar = ttk.Frame(self)
        bar.grid(row=1, column=0, sticky="ew", pady=(20, 14))
        SearchBar(bar, self._on_search, "title / author / category").pack(side="left")
        ttk.Button(bar, text="Delete", style="Danger.TButton", command=self.delete_book).pack(side="right", padx=(6, 0))
        ttk.Button(bar, text="Edit", command=self.edit_book).pack(side="right", padx=(6, 0))
        ttk.Button(bar, text="Add book", style="Accent.TButton", command=self.add_book).pack(side="right")
        self.table = DataTable(self, [("id", "ID", 60), ("title", "Title", 280), ("author", "Author", 190),
                                      ("category", "Category", 130), ("quantity", "Quantity", 80),
                                      ("available", "Available", 80), ("status", "Status", 100)])
        self.table.grid(row=2, column=0, sticky="nsew")
        self.table.on_double_click(self.edit_book)

    def _on_search(self, text):
        self.search = text
        self.refresh()

    def refresh(self):
        ok, rows = run_guarded(self, dao.list_books, self.search)
        if ok:
            self.table.load(rows)

    def add_book(self):
        def save(values):
            dao.add_book(**validation.validate_book(values))
            self.refresh()
        FormDialog(self, "Add book", FIELDS, save, initial={"quantity": "1"}, submit_text="Add")

    def edit_book(self):
        row = self.table.selected()
        if not need_selection(self, row, "book"):
            return

        def save(values):
            dao.update_book(row["id"], **validation.validate_book(values))
            self.refresh()
        FormDialog(self, f"Edit book #{row['id']}", FIELDS, save, initial=row)

    def delete_book(self):
        row = self.table.selected()
        if not need_selection(self, row, "book"):
            return
        if messagebox.askyesno(
                "Delete book", f"Delete '{row['title']}'?\n\nIts returned-loan history will also be "
                "removed. This cannot be undone.", icon="warning", parent=self):
            ok, _ = run_guarded(self, dao.delete_book, row["id"])
            if ok:
                self.refresh()
