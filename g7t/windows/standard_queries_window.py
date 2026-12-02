"""Window for running predefined ("standard") SQL queries.

The SQL of the selected query is shown read-only. The pen button (✎) makes
it editable; Exec always runs the SQL as shown, so a hand-modified query is
executed as modified. Changes are not saved to the query file; ↺ restores
the saved SQL, and choosing another query discards them (after asking).
"""

import threading
import tkinter as tk
from tkinter import messagebox, ttk

from ..config.settings_store import ConfigError
from ..db import client as db_client
from ..db.connections import ConnectionManager
from ..db.standard_queries import load_standard_queries
from ..utils.window_helpers import center_on_screen
from ..version import APP_NAME
from ..widgets.result_table import ResultTable
from ..widgets.tooltip import Tooltip

READONLY_BG = "#fafafa"
EDIT_BG = "#ffffff"
MODIFIED_SUFFIX = " (modified)"
NO_ROWS_TEXT = "Rows: –"

WIDTH = 950
HEIGHT = 560
MIN_WIDTH = 600
MIN_HEIGHT = 350


class StandardQueriesWindow(tk.Toplevel):
    """Pick a DB connection and a standard query, run it, show the result."""

    def __init__(self, master):
        super().__init__(master)
        self.title(f"{APP_NAME} - Standard Queries")
        self.minsize(MIN_WIDTH, MIN_HEIGHT)
        center_on_screen(self, WIDTH, HEIGHT)

        self.connection_var = tk.StringVar()
        self.query_var = tk.StringVar()
        self.status_var = tk.StringVar()
        self.rows_var = tk.StringVar(value=NO_ROWS_TEXT)
        self.edit_var = tk.BooleanVar(value=False)
        self.queries = []
        self._shown_query = None  # query whose SQL is in the text box
        self._query_thread = None
        self._query_outcome = None

        self._build_ui()
        self._load_queries()
        self._load_connections()
        self._on_query_selected()

        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda event: self.close())
        self.bind("<F5>", lambda event: self.execute())

    # --- UI ----------------------------------------------------------------

    def _build_ui(self):
        top = ttk.Frame(self, padding=(10, 10, 10, 6))
        top.pack(fill="x")
        top.columnconfigure(3, weight=1)

        ttk.Label(top, text="Connection:").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.connection_box = ttk.Combobox(
            top, textvariable=self.connection_var, state="readonly", width=24,
            postcommand=self._refresh_connection_list,
        )
        self.connection_box.grid(row=0, column=1, sticky="w", padx=(0, 14))

        ttk.Label(top, text="Query:").grid(row=0, column=2, sticky="w", padx=(0, 6))
        self.query_box = ttk.Combobox(top, textvariable=self.query_var, state="readonly")
        self.query_box.grid(row=0, column=3, sticky="ew", padx=(0, 10))
        self.query_box.bind("<<ComboboxSelected>>", self._on_query_selected)

        self.exec_button = ttk.Button(top, text="Exec", command=self.execute)
        self.exec_button.grid(row=0, column=4, sticky="e")

        # SQL of the selected query: read-only until the pen button is pressed
        sql_frame = ttk.Frame(self)
        sql_frame.pack(fill="x", padx=10)
        sql_frame.columnconfigure(0, weight=1)

        self.sql_text = tk.Text(sql_frame, height=4, wrap="word", relief="solid",
                                borderwidth=1, font=("Consolas", 9), undo=True,
                                background=READONLY_BG)
        self.sql_text.grid(row=0, column=0, rowspan=2, sticky="ew")
        sql_scroll = ttk.Scrollbar(sql_frame, orient="vertical", command=self.sql_text.yview)
        sql_scroll.grid(row=0, column=1, rowspan=2, sticky="ns")
        self.sql_text.configure(yscrollcommand=sql_scroll.set, state="disabled")
        self.sql_text.bind("<<Modified>>", self._on_sql_modified)
        self.sql_text.bind("<Control-Return>", self._on_ctrl_enter)

        self.edit_button = ttk.Checkbutton(
            sql_frame, text="✎", style="Toolbutton", width=3,
            variable=self.edit_var, command=self._toggle_edit,
        )
        self.edit_button.grid(row=0, column=2, sticky="n", padx=(4, 0))
        Tooltip(self.edit_button, "Edit the SQL by hand\n(Exec runs the SQL as shown)")

        self.reset_button = ttk.Button(
            sql_frame, text="↺", style="Toolbutton", width=3,
            command=self.reset_sql, state="disabled",
        )
        self.reset_button.grid(row=1, column=2, sticky="n", padx=(4, 0), pady=(2, 0))
        Tooltip(self.reset_button, "Restore the saved SQL of this query")

        # Status bar first, so it keeps its place at the bottom:
        # message on the left, number of rows returned on the right.
        status_bar = ttk.Frame(self)
        status_bar.pack(side="bottom", fill="x")
        self.rows_label = ttk.Label(status_bar, textvariable=self.rows_var, relief="sunken",
                                    anchor="e", padding=(8, 2), width=22,
                                    font=("Segoe UI", 9, "bold"))
        self.rows_label.pack(side="right")
        ttk.Label(status_bar, textvariable=self.status_var, relief="sunken", anchor="w",
                  padding=(6, 2)).pack(side="left", fill="x", expand=True)

        self.table = ResultTable(self)
        self.table.pack(fill="both", expand=True, padx=10, pady=(6, 8))

    # --- data --------------------------------------------------------------

    def _load_queries(self):
        self.queries, warnings, added = load_standard_queries()
        self.query_box.configure(values=[q.name for q in self.queries])
        if self.queries:
            self.query_var.set(self.queries[0].name)
        if added:
            self.status_var.set("New standard queries added: " + ", ".join(added))
        if warnings:
            self.after_idle(lambda: messagebox.showwarning(
                "Standard queries", "\n\n".join(warnings), parent=self))

    def _load_connections(self):
        self.manager = ConnectionManager()
        try:
            self.manager.load()
        except ConfigError as exc:
            self.status_var.set(str(exc))
        self._refresh_connection_list(reload=False)

    def _refresh_connection_list(self, reload=True):
        """Fill the connection dropdown (re-reading files picks up config changes)."""
        if reload:
            try:
                self.manager.load()
            except ConfigError:
                pass
        names = self.manager.names()
        self.connection_box.configure(values=names)
        current = self.connection_var.get()
        if current not in names:
            self.connection_var.set(names[0] if names else "")
        if not names:
            self.status_var.set("No DB connections configured - add one in Config.")

    def _selected_query(self):
        name = self.query_var.get()
        return next((q for q in self.queries if q.name == name), None)

    def close(self):
        """Close the window, asking first if the SQL was modified."""
        if self.is_sql_modified() and not messagebox.askyesno(
            "Modified SQL", "You have modified the SQL. Close anyway?", parent=self
        ):
            return
        self.destroy()

    def _on_query_selected(self, event=None):
        query = self._selected_query()
        if query is not None and query is self._shown_query:
            return  # same query chosen again: keep any edits
        if self._shown_query is not None and self.is_sql_modified():
            if not messagebox.askyesno(
                "Modified SQL",
                f"You have modified the SQL of '{self._shown_query.name}'.\n"
                "Discard your changes?",
                parent=self,
            ):
                self.query_var.set(self._shown_query.name)  # stay on the current query
                return
        self._show_sql(query)

    # --- SQL editing -------------------------------------------------------

    def current_sql(self):
        return self.sql_text.get("1.0", "end-1c").strip()

    def is_sql_modified(self):
        query = self._shown_query
        return query is not None and self.current_sql() != query.sql.strip()

    def _show_sql(self, query):
        """Put the saved SQL of `query` in the text box and leave edit mode."""
        self._shown_query = query
        self.sql_text.configure(state="normal")
        self.sql_text.delete("1.0", "end")
        if query:
            self.sql_text.insert("1.0", query.sql)
        self.sql_text.edit_reset()  # clear undo history
        self.sql_text.edit_modified(False)
        self.edit_var.set(False)
        self._toggle_edit()
        self._update_modified_state()

    def _toggle_edit(self):
        editing = self.edit_var.get()
        self.sql_text.configure(
            state="normal" if editing else "disabled",
            background=EDIT_BG if editing else READONLY_BG,
        )
        if editing:
            self.sql_text.focus_set()
            self.sql_text.mark_set("insert", "end-1c")

    def reset_sql(self):
        """Restore the saved SQL of the selected query."""
        self._show_sql(self._selected_query())

    def _on_sql_modified(self, event=None):
        if self.sql_text.edit_modified():
            self.sql_text.edit_modified(False)  # re-arm the event
            self._update_modified_state()

    def _update_modified_state(self):
        self.reset_button.configure(state="normal" if self.is_sql_modified() else "disabled")

    def _on_ctrl_enter(self, event=None):
        self.execute()
        return "break"  # do not insert a newline

    # --- execution ---------------------------------------------------------

    def execute(self):
        """Run the SQL shown (saved or hand-modified) on the selected connection."""
        if self._query_thread is not None:
            return
        query = self._selected_query()
        if query is None:
            self._error("Please select a query.")
            return
        sql = self.current_sql()
        if not sql:
            self._error("The SQL is empty.")
            return
        label = query.name + (MODIFIED_SUFFIX if sql != query.sql.strip() else "")

        self._refresh_connection_list()  # use the latest saved connection data
        conn = self.manager.get(self.connection_var.get())
        if conn is None:
            self._error("Please select a DB connection (add one in Config if the list is empty).")
            return
        if conn.password_unreadable:
            self._error(
                f"Invalid password for DB connection '{conn.name}'.\n"
                "Please re-enter it in Config."
            )
            return

        self.exec_button.configure(state="disabled")
        self.configure(cursor="watch")
        self.status_var.set(f"Running '{label}' on {conn.name}…")
        self._query_outcome = None

        def worker():
            try:
                self._query_outcome = ("ok", conn, label, db_client.run_query(conn, sql))
            except db_client.DbClientError as exc:
                self._query_outcome = ("error", conn, label, str(exc))
            except Exception as exc:  # unexpected - still report it
                self._query_outcome = ("error", conn, label, f"Unexpected error: {exc}")

        self._query_thread = threading.Thread(target=worker, daemon=True)
        self._query_thread.start()
        self.after(100, self._poll_query)

    def _poll_query(self):
        try:
            if not self.winfo_exists():
                return  # window closed while the query was running
        except tk.TclError:
            return  # application closed
        if self._query_thread is not None and self._query_thread.is_alive():
            self.after(100, self._poll_query)
            return
        self._query_thread = None
        self.exec_button.configure(state="normal")
        self.configure(cursor="")

        status, conn, label, payload = self._query_outcome
        if status == "error":
            self.status_var.set(f"'{label}' failed on {conn.name}.")
            self._error(f"Query '{label}' failed on {conn.name}.\n\n{payload}")
            return

        result = payload
        timing = f"{result.elapsed:.2f} s"
        if not result.columns:
            self.table.clear()
            self.rows_var.set("Rows: 0")
            self.status_var.set(
                f"{conn.name} · {label}: no result set, "
                f"{result.affected_rows} row(s) affected (not committed) · {timing}"
            )
            return
        self.table.show(result.columns, result.rows)
        count = len(result.rows)
        if result.truncated:
            self.rows_var.set(f"Rows: {count:,}+ (limit)".replace(",", " "))
            detail = f"first {count} rows shown (limit {db_client.MAX_ROWS})"
        else:
            self.rows_var.set(f"Rows: {count:,}".replace(",", " "))
            detail = f"{count} row(s)"
        self.status_var.set(f"{conn.name} · {label}: {detail} · {timing}")

    def _error(self, message):
        messagebox.showerror("Standard Queries", message, parent=self)
