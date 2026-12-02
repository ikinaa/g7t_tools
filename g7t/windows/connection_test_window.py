"""Window showing the result of a database connection test."""

import tkinter as tk
from tkinter import ttk

from ..db.client import SYSTEM_SCHEMAS
from ..utils.window_helpers import center_on_screen
from ..version import APP_NAME

WIDTH = 400
HEIGHT = 470


class ConnectionTestWindow(tk.Toplevel):
    """Shows server version and available databases/schemas.

    If `on_use_database` is given, a "Use as default" button lets the user
    copy the selected database into the connection form.
    """

    def __init__(self, master, connection_name, result, on_use_database=None):
        super().__init__(master)
        self.title(f"{APP_NAME} - Connection test")
        self.minsize(340, 420)
        self.transient(master)
        center_on_screen(self, WIDTH, HEIGHT)
        self.result = result
        self.on_use_database = on_use_database
        self.show_system = tk.BooleanVar(value=False)
        self._build_ui(connection_name)
        self._fill_list()
        self.bind("<Escape>", lambda event: self.destroy())
        self.grab_set()  # modal: keep focus until closed
        self.focus_set()

    def _build_ui(self, connection_name):
        body = ttk.Frame(self, padding=12)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        body.rowconfigure(3, weight=1)

        ttk.Label(
            body, text="✔ Connection successful", foreground="green",
            font=("Segoe UI", 11, "bold"),
        ).grid(row=0, column=0, sticky="w")
        name = connection_name or "(unsaved connection)"
        ttk.Label(body, text=f"{name}\nServer: {self.result.server_version}").grid(
            row=1, column=0, sticky="w", pady=(4, 8)
        )

        self.count_label = ttk.Label(body)
        self.count_label.grid(row=2, column=0, sticky="w")

        list_frame = ttk.Frame(body)
        list_frame.grid(row=3, column=0, sticky="nsew", pady=(4, 0))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        self.listbox = tk.Listbox(list_frame, activestyle="none", exportselection=False)
        self.listbox.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.listbox.configure(yscrollcommand=scroll.set)

        ttk.Checkbutton(
            body, text="Show system schemas", variable=self.show_system,
            command=self._fill_list,
        ).grid(row=4, column=0, sticky="w", pady=(4, 0))

        if not self.result.default_database_found:
            ttk.Label(
                body,
                text="⚠ The configured database is not in this list (it does not "
                     "exist or this user has no rights on it).",
                foreground="#b35c00", wraplength=360, justify="left",
            ).grid(row=5, column=0, sticky="w", pady=(6, 0))

        ttk.Label(
            body, text="Only databases this user has rights on are listed.",
            foreground="gray",
        ).grid(row=6, column=0, sticky="w", pady=(4, 0))

        buttons = ttk.Frame(self, padding=(12, 0, 12, 12))
        buttons.pack(fill="x", side="bottom")
        ttk.Button(buttons, text="Close", command=self.destroy).pack(side="right")
        if self.on_use_database:
            self.use_button = ttk.Button(
                buttons, text="Use as default database", command=self._use_selected,
                state="disabled",
            )
            self.use_button.pack(side="right", padx=(0, 6))
            self.listbox.bind("<<ListboxSelect>>", self._on_select)
            self.listbox.bind("<Double-Button-1>", lambda event: self._use_selected())

    def _visible_databases(self):
        if self.show_system.get():
            return list(self.result.databases)
        return [d for d in self.result.databases if d.casefold() not in SYSTEM_SCHEMAS]

    def _fill_list(self):
        names = self._visible_databases()
        self.listbox.delete(0, "end")
        for name in names:
            self.listbox.insert("end", name)
        self.count_label.configure(text=f"Databases / schemas: {len(names)}")
        if self.on_use_database:
            self.use_button.configure(state="disabled")

    def _on_select(self, event=None):
        state = "normal" if self.listbox.curselection() else "disabled"
        self.use_button.configure(state=state)

    def _use_selected(self):
        selection = self.listbox.curselection()
        if not selection or not self.on_use_database:
            return
        self.on_use_database(self.listbox.get(selection[0]))
        self.destroy()
