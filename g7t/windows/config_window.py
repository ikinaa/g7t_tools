"""Configuration window.

Each group of settings is a tab (see g7t/windows/config_tabs/).
"""

import tkinter as tk
from tkinter import ttk

from ..utils.window_helpers import center_on_screen
from ..version import APP_NAME
from .config_tabs import DbConnectionsTab

CONFIG_WIDTH = 620
CONFIG_HEIGHT = 410
MIN_WIDTH = 540
MIN_HEIGHT = 390


class ConfigWindow(tk.Toplevel):
    """Configuration window."""

    def __init__(self, master):
        super().__init__(master)
        self.title(f"{APP_NAME} - Config")
        self.minsize(MIN_WIDTH, MIN_HEIGHT)
        self.transient(master)  # stays on top of the main window
        center_on_screen(self, CONFIG_WIDTH, CONFIG_HEIGHT)
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda event: self.close())

    def _build_ui(self):
        # Close button first so it keeps its space at the bottom.
        buttons = ttk.Frame(self, padding=(10, 0, 10, 10))
        buttons.pack(fill="x", side="bottom")
        ttk.Button(buttons, text="Close", command=self.close).pack(side="right")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.db_tab = DbConnectionsTab(self.notebook)
        self.notebook.add(self.db_tab, text="DB connections")

    def close(self):
        """Close the window, asking first if there are unsaved edits."""
        if self.db_tab.confirm_discard():
            self.destroy()
