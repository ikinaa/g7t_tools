"""Configuration window."""

import tkinter as tk
from tkinter import ttk

from ..utils.window_helpers import center_on_screen
from ..version import APP_NAME

CONFIG_WIDTH = 400
CONFIG_HEIGHT = 300
MIN_WIDTH = 300
MIN_HEIGHT = 200


class ConfigWindow(tk.Toplevel):
    """Configuration window (placeholder for future settings)."""

    def __init__(self, master):
        super().__init__(master)
        self.title(f"{APP_NAME} - Config")
        self.minsize(MIN_WIDTH, MIN_HEIGHT)
        self.transient(master)  # stays on top of the main window
        center_on_screen(self, CONFIG_WIDTH, CONFIG_HEIGHT)
        self._build_ui()
        self.bind("<Escape>", lambda event: self.destroy())

    def _build_ui(self):
        body = ttk.Frame(self, padding=15)
        body.pack(fill="both", expand=True)

        ttk.Label(body, text="Configuration", font=("Segoe UI", 12, "bold")).pack(
            anchor="w"
        )
        ttk.Label(body, text="No settings available yet.").pack(anchor="w", pady=(10, 0))

        buttons = ttk.Frame(self, padding=(15, 0, 15, 15))
        buttons.pack(fill="x", side="bottom")
        ttk.Button(buttons, text="Close", command=self.destroy).pack(side="right")
