"""Config tab: manage named MySQL / MariaDB connections."""

import threading
import tkinter as tk
from dataclasses import replace
from tkinter import messagebox, ttk

from ...config.settings_store import ConfigError
from ...db import client as db_client
from ...db.connections import (
    DEFAULT_PORT,
    ConnectionManager,
    DbConnection,
    InvalidConnectionError,
)
from ...utils import secret
from ..connection_test_window import ConnectionTestWindow

FIELDS = ("name", "host", "port", "user", "password", "database")
LABELS = {
    "name": "Name:",
    "host": "Host:",
    "port": "Port:",
    "user": "User:",
    "password": "Password:",
    "database": "Database:",
}


class DbConnectionsTab(ttk.Frame):
    """List of named connections on the left, edit form on the right."""

    def __init__(self, master, manager=None):
        super().__init__(master, padding=10)
        self.manager = manager or ConnectionManager()
        self.vars = {field: tk.StringVar() for field in FIELDS}
        self.show_password = tk.BooleanVar(value=False)
        self._editing_name = None  # name of the connection loaded in the form
        self._snapshot = None      # form values when last loaded/saved
        self._ignore_select = False
        self._test_thread = None
        self._test_outcome = None
        self._list_names = []      # connection name for each listbox row

        self._build_ui()
        self._load_connections()
        self.new_connection()

    # --- UI ----------------------------------------------------------------

    def _build_ui(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # Left: connection list + New/Delete
        left = ttk.Frame(self)
        left.grid(row=0, column=0, sticky="nsw", padx=(0, 10))
        left.rowconfigure(0, weight=1)

        self.listbox = tk.Listbox(left, width=22, exportselection=False, activestyle="none")
        self.listbox.grid(row=0, column=0, columnspan=2, sticky="nsew")
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.listbox.yview)
        scroll.grid(row=0, column=2, sticky="ns")
        self.listbox.configure(yscrollcommand=scroll.set)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        self.new_button = ttk.Button(left, text="New", command=self.new_connection)
        self.new_button.grid(row=1, column=0, sticky="ew", pady=(6, 0), padx=(0, 3))
        self.delete_button = ttk.Button(left, text="Delete", command=self.delete_connection)
        self.delete_button.grid(row=1, column=1, sticky="ew", pady=(6, 0))

        # Right: edit form
        form = ttk.Frame(self)
        form.grid(row=0, column=1, sticky="nsew")
        form.columnconfigure(1, weight=1)

        self.entries = {}
        for row, field in enumerate(FIELDS):
            ttk.Label(form, text=LABELS[field]).grid(row=row, column=0, sticky="w", pady=3, padx=(0, 8))
            entry = ttk.Entry(form, textvariable=self.vars[field])
            if field == "password":
                entry.configure(show="•")
            if field == "port":
                entry.configure(width=8)
                entry.grid(row=row, column=1, sticky="w", pady=3)
            else:
                entry.grid(row=row, column=1, sticky="ew", pady=3)
            self.entries[field] = entry

        ttk.Checkbutton(
            form, text="Show password", variable=self.show_password,
            command=self._toggle_password,
        ).grid(row=len(FIELDS), column=1, sticky="w")

        # Shown when the stored password could not be decrypted.
        self.password_hint = ttk.Label(
            form, foreground="#c00000", wraplength=300, justify="left"
        )
        self.password_hint.grid(row=len(FIELDS) + 1, column=0, columnspan=2, sticky="w")

        actions = ttk.Frame(form)
        actions.grid(row=len(FIELDS) + 2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.test_status = ttk.Label(actions, foreground="gray")
        self.test_status.pack(side="left")
        self.save_button = ttk.Button(actions, text="Save", command=self.save_connection)
        self.save_button.pack(side="right")
        self.test_button = ttk.Button(actions, text="Test", command=self.test_connection)
        self.test_button.pack(side="right", padx=(0, 6))

        # Bottom: where the data is stored, and whether passwords are encrypted
        if secret.is_protection_available():
            protection = "Passwords are encrypted for your Windows account (DPAPI)."
        else:
            protection = "Passwords are stored as plain text on this platform."
        ttk.Label(
            self,
            text=f"Stored in: {self.manager.directory} (one file per connection)\n{protection}",
            foreground="gray",
            wraplength=520,
            justify="left",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(10, 0))

        for entry in self.entries.values():
            entry.bind("<Return>", lambda event: self.save_connection())

    def _toggle_password(self):
        self.entries["password"].configure(show="" if self.show_password.get() else "•")

    # --- data <-> form -----------------------------------------------------

    def _load_connections(self):
        try:
            self.manager.load()
        except ConfigError as exc:
            self._error(str(exc))
            return
        self._refresh_list()
        # Show messages after the window is visible so dialogs have a parent on screen.
        self.after_idle(self._show_load_messages)

    def _show_load_messages(self):
        parent = self.winfo_toplevel()
        if self.manager.notices:
            messagebox.showinfo("DB connections", "\n\n".join(self.manager.notices), parent=parent)
        if self.manager.warnings:
            messagebox.showwarning("DB connections", "\n\n".join(self.manager.warnings), parent=parent)
        if self.manager.unreadable:
            names = self.manager.unreadable
            if len(names) == 1:
                title = f"Invalid password for DB connection '{names[0]}'."
            else:
                title = "Invalid password for these DB connections:\n  " + "\n  ".join(names)
            messagebox.showwarning(
                "Invalid password",
                f"{title}\n\nThe stored password could not be decrypted (it was saved "
                "by another Windows user or on another computer).\n\n"
                "Please re-enter the password and click Save.",
                parent=parent,
            )

    def _refresh_list(self, select_name=None):
        self._ignore_select = True
        self.listbox.delete(0, "end")
        self._list_names = self.manager.names()
        unreadable = {n.casefold() for n in self.manager.unreadable}
        for name in self._list_names:
            label = f"⚠ {name}" if name.casefold() in unreadable else name
            self.listbox.insert("end", label)
        if select_name is not None:
            keys = [n.casefold() for n in self._list_names]
            if select_name.casefold() in keys:
                index = keys.index(select_name.casefold())
                self.listbox.selection_set(index)
                self.listbox.see(index)
        self._ignore_select = False
        self._update_buttons()

    def _form_values(self):
        return {field: self.vars[field].get() for field in FIELDS}

    def _fill_form(self, conn):
        self.vars["name"].set(conn.name if conn else "")
        self.vars["host"].set(conn.host if conn else "")
        self.vars["port"].set(str(conn.port if conn else DEFAULT_PORT))
        self.vars["user"].set(conn.user if conn else "")
        self.vars["password"].set(conn.password if conn else "")
        self.vars["database"].set(conn.database if conn else "")
        self._editing_name = conn.name if conn else None
        self._snapshot = self._form_values()
        if conn and conn.password_unreadable:
            self.password_hint.configure(
                text="Invalid password for this DB connection (it could not be "
                     "decrypted). Please re-enter it and click Save."
            )
        else:
            self.password_hint.configure(text="")
        self._update_buttons()

    def _connection_from_form(self):
        values = self._form_values()
        port_text = values["port"].strip() or str(DEFAULT_PORT)
        try:
            port = int(port_text)
        except ValueError:
            raise InvalidConnectionError("Port must be a number between 1 and 65535.")
        return DbConnection(
            name=values["name"], host=values["host"], port=port,
            user=values["user"], password=values["password"],
            database=values["database"],
        )

    def has_unsaved_changes(self):
        return self._snapshot is not None and self._form_values() != self._snapshot

    def confirm_discard(self):
        """Ask before throwing away unsaved edits. True = OK to continue."""
        if not self.has_unsaved_changes():
            return True
        return messagebox.askyesno(
            "Unsaved changes",
            "The current connection has unsaved changes.\nDiscard them?",
            parent=self.winfo_toplevel(),
        )

    def _update_buttons(self):
        state = "normal" if self._editing_name else "disabled"
        self.delete_button.configure(state=state)

    # --- actions -----------------------------------------------------------

    def _on_select(self, event=None):
        if self._ignore_select:
            return
        selection = self.listbox.curselection()
        if not selection:
            return
        name = self._list_names[selection[0]]
        if name == self._editing_name:
            return
        if not self.confirm_discard():
            # Put the selection back where it was.
            self._refresh_list(select_name=self._editing_name)
            return
        self._fill_form(self.manager.get(name))

    def new_connection(self):
        if self._snapshot is not None and not self.confirm_discard():
            return
        self._ignore_select = True
        self.listbox.selection_clear(0, "end")
        self._ignore_select = False
        self._fill_form(None)
        self.entries["name"].focus_set()

    def save_connection(self):
        try:
            conn = self._connection_from_form()
            saved = self.manager.upsert(conn, original_name=self._editing_name)
        except InvalidConnectionError as exc:
            self._error(str(exc))
            return
        except (ConfigError, secret.SecretError) as exc:
            self._error(f"Could not save the connection:\n{exc}")
            return
        self._refresh_list(select_name=saved.name)
        self._fill_form(saved)

    def delete_connection(self):
        name = self._editing_name
        if not name:
            return
        if not messagebox.askyesno(
            "Delete connection", f"Delete the connection '{name}'?",
            parent=self.winfo_toplevel(),
        ):
            return
        try:
            self.manager.delete(name)
        except ConfigError as exc:
            self._error(f"Could not delete the connection:\n{exc}")
            return
        self._refresh_list()
        self._fill_form(None)

    def test_connection(self):
        """Test the values currently in the form (saved or not) in a background thread."""
        if self._test_thread is not None:
            return
        try:
            conn = self._connection_from_form()
            # The name is not needed to test; validate everything else.
            replace(conn, name=conn.name or "-").validate()
        except InvalidConnectionError as exc:
            self._error(str(exc))
            return
        editing = self.manager.get(self._editing_name) if self._editing_name else None
        if editing and editing.password_unreadable and not conn.password:
            self._error(
                f"Invalid password for DB connection '{editing.name}'.\n"
                "Please re-enter the password before testing."
            )
            self.entries["password"].focus_set()
            return

        self.test_button.configure(state="disabled")
        self.test_status.configure(text=f"Connecting to {conn.host}:{conn.port}…")
        self.configure(cursor="watch")
        self._test_outcome = None

        def worker():
            try:
                self._test_outcome = ("ok", conn, db_client.test_connection(conn))
            except db_client.DbClientError as exc:
                self._test_outcome = ("error", conn, str(exc))
            except Exception as exc:  # unexpected - still report it
                self._test_outcome = ("error", conn, f"Unexpected error: {exc}")

        self._test_thread = threading.Thread(target=worker, daemon=True)
        self._test_thread.start()
        self.after(100, self._poll_test)

    def _poll_test(self):
        try:
            if not self.winfo_exists():
                return  # window closed while testing
        except tk.TclError:
            return  # application closed while testing
        if self._test_thread is not None and self._test_thread.is_alive():
            self.after(100, self._poll_test)
            return
        self._test_thread = None
        self.test_button.configure(state="normal")
        self.test_status.configure(text="")
        self.configure(cursor="")
        status, conn, payload = self._test_outcome
        if status == "error":
            messagebox.showerror(
                "Connection test failed",
                f"Could not connect to {conn.host}:{conn.port} as '{conn.user}'.\n\n{payload}",
                parent=self.winfo_toplevel(),
            )
            return
        ConnectionTestWindow(
            self.winfo_toplevel(), conn.name.strip(), payload,
            on_use_database=lambda name: self.vars["database"].set(name),
        )

    def _error(self, message):
        messagebox.showerror("DB connections", message, parent=self.winfo_toplevel())
