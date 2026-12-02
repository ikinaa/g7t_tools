"""Main application window."""

import tkinter as tk
from tkinter import ttk

from ..utils.window_helpers import center_on_screen
from ..version import APP_NAME, __version__
from .config_window import ConfigWindow
from .standard_queries_window import StandardQueriesWindow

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
        self.queries_window = None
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

        self.queries_button = ttk.Button(
            self.content, text="Standard Queries", command=self.open_standard_queries
        )
        self.queries_button.pack(side="top", fill="x", pady=(6, 0))

    def open_config(self):
        """Open the config window, or bring it to the front if already open."""
        self.config_window = self._open_single(self.config_window, ConfigWindow)

    def open_standard_queries(self):
        """Open the standard queries window, or bring it to the front."""
        self.queries_window = self._open_single(self.queries_window, StandardQueriesWindow)

    def _open_single(self, window, window_class):
        """Show `window` if it is still open, otherwise create a new one."""
        if window is not None and window.winfo_exists():
            window.deiconify()
            window.lift()
            window.focus_set()
            return window
        window = window_class(self)
        window.focus_set()
        return window
