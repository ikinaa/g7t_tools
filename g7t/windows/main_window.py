"""Main application window."""

import tkinter as tk
from tkinter import ttk

from ..utils.window_helpers import center_on_screen
from ..version import APP_NAME, __version__
from .config_window import ConfigWindow

# Small, tool-palette style window.
DEFAULT_WIDTH = 150
DEFAULT_HEIGHT = 250
MIN_WIDTH = 150
MIN_HEIGHT = 250


class MainWindow(tk.Tk):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} v{__version__}")
        self.minsize(MIN_WIDTH, MIN_HEIGHT)
        center_on_screen(self, DEFAULT_WIDTH, DEFAULT_HEIGHT)
        self.config_window = None
        self._build_ui()

    def _build_ui(self):
        """Create the window contents."""
        # Status bar (packed first so it always keeps its space at the bottom)
        self.status_var = tk.StringVar(value=f"v{__version__}")
        ttk.Label(
            self,
            textvariable=self.status_var,
            relief="sunken",
            anchor="w",
            padding=(6, 2),
        ).pack(side="bottom", fill="x")

        # Main content area
        self.content = ttk.Frame(self, padding=8)
        self.content.pack(fill="both", expand=True)

        self.config_button = ttk.Button(
            self.content, text="Config", command=self.open_config
        )
        self.config_button.pack(side="top", fill="x")

    def open_config(self):
        """Open the config window, or bring it to the front if already open."""
        if self.config_window is not None and self.config_window.winfo_exists():
            self.config_window.deiconify()
            self.config_window.lift()
            self.config_window.focus_set()
            return
        self.config_window = ConfigWindow(self)
        self.config_window.focus_set()
