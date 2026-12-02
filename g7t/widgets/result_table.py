"""Scrollable table for showing query results.

Clicking a column header sorts the rows by that column (A→Z); clicking the
same header again reverses the order (Z→A). Sorting uses the original values,
so numbers and dates sort numerically/chronologically; NULL sorts first.
"""

import datetime
import decimal
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

NULL_TEXT = "NULL"
MAX_CELL_CHARS = 300      # longer values are shortened in the table
MAX_BINARY_BYTES = 32     # binary values are shown as hex, up to this many bytes
MIN_COLUMN_WIDTH = 50     # pixels
MAX_COLUMN_WIDTH = 400    # pixels
WIDTH_SAMPLE_ROWS = 200   # rows measured to choose column widths
ARROW_UP = " ▲"
ARROW_DOWN = " ▼"


def format_value(value):
    """Turn a database value into a single line of text for the table."""
    if value is None:
        return NULL_TEXT
    if isinstance(value, (bytes, bytearray)):
        data = bytes(value)
        text = "0x" + data[:MAX_BINARY_BYTES].hex().upper()
        return text + "…" if len(data) > MAX_BINARY_BYTES else text
    if isinstance(value, datetime.datetime):
        text = value.isoformat(sep=" ")
        return text[:-3] if value.microsecond else text  # milliseconds are enough
    if isinstance(value, (datetime.date, datetime.time, datetime.timedelta, decimal.Decimal)):
        return str(value)
    text = str(value).replace("\r\n", " ⏎ ").replace("\n", " ⏎ ").replace("\r", " ⏎ ")
    text = text.replace("\t", " ")
    if len(text) > MAX_CELL_CHARS:
        text = text[:MAX_CELL_CHARS] + "…"
    return text


def sort_key(value):
    """Key that orders values of one column sensibly, even with mixed types.

    NULL first, then numbers, date/times, durations, binary data, and text
    (case-insensitive). Values of different types never get compared directly.
    """
    if value is None:
        return (0, 0)
    if isinstance(value, bool):
        return (1, int(value))
    if isinstance(value, (int, float, decimal.Decimal)):
        return (1, value)
    if isinstance(value, datetime.datetime):
        return (2, value.isoformat(sep=" "))
    if isinstance(value, datetime.date):
        return (2, value.isoformat())
    if isinstance(value, datetime.time):
        return (2, value.isoformat())
    if isinstance(value, datetime.timedelta):
        return (3, value.total_seconds())
    if isinstance(value, (bytes, bytearray)):
        return (4, bytes(value))
    text = str(value)
    return (5, text.casefold(), text)


class ResultTable(ttk.Frame):
    """A Treeview with both scrollbars; call show() with columns and rows."""

    def __init__(self, master):
        super().__init__(master)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(self, show="headings", selectmode="extended")
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        xscroll.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

        self.tree.tag_configure("odd", background="#f4f6f8")

        self._columns = []      # column names
        self._raw = {}          # tree item id -> original row values
        self.sort_column = None  # index of the column currently sorted on
        self.sort_descending = False

    def clear(self):
        self.tree.delete(*self.tree.get_children())
        self.tree.configure(columns=())
        self._columns, self._raw = [], {}
        self.sort_column, self.sort_descending = None, False

    def show(self, columns, rows):
        """Replace the table contents."""
        self.clear()
        # Internal column ids are positional, so duplicate column names work.
        ids = [f"c{i}" for i in range(len(columns))]
        self.tree.configure(columns=ids)

        texts = [[format_value(v) for v in row] for row in rows]
        font = tkfont.nametofont("TkDefaultFont")
        heading_font = tkfont.nametofont("TkHeadingFont")
        for i, (col_id, name) in enumerate(zip(ids, columns)):
            width = heading_font.measure(str(name) + ARROW_DOWN) + 20
            for row in texts[:WIDTH_SAMPLE_ROWS]:
                width = max(width, font.measure(row[i]) + 16)
            width = max(MIN_COLUMN_WIDTH, min(width, MAX_COLUMN_WIDTH))
            self.tree.heading(col_id, text=str(name), anchor="w",
                              command=lambda index=i: self.toggle_sort(index))
            self.tree.column(col_id, width=width, minwidth=MIN_COLUMN_WIDTH,
                             stretch=False, anchor="w")

        self._columns = [str(c) for c in columns]
        for index, (row, text_row) in enumerate(zip(rows, texts)):
            item = self.tree.insert("", "end", values=text_row,
                                    tags=("odd",) if index % 2 else ())
            self._raw[item] = row

    def row_count(self):
        return len(self.tree.get_children())

    # --- sorting -----------------------------------------------------------

    def toggle_sort(self, column_index):
        """Header click: sort A→Z, or reverse if this column is already sorted."""
        if column_index == self.sort_column:
            descending = not self.sort_descending
        else:
            descending = False
        self.sort_by(column_index, descending)

    def sort_by(self, column_index, descending=False):
        items = list(self.tree.get_children())
        items.sort(key=lambda item: sort_key(self._raw[item][column_index]),
                   reverse=descending)
        for position, item in enumerate(items):
            self.tree.move(item, "", position)
            self.tree.item(item, tags=("odd",) if position % 2 else ())
        self.sort_column, self.sort_descending = column_index, descending
        self._update_headings()

    def _update_headings(self):
        for i, name in enumerate(self._columns):
            arrow = ""
            if i == self.sort_column:
                arrow = ARROW_DOWN if self.sort_descending else ARROW_UP
            self.tree.heading(f"c{i}", text=name + arrow)
