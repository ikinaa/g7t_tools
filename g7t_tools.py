"""
g7t Tools - a windowed desktop toolbox.

Run with:
    python g7t_tools.py

Uses only the Python standard library (tkinter).
"""

import tkinter as tk
from tkinter import ttk

# Single authoritative project version (Semantic Versioning: MAJOR.MINOR.PATCH).
__version__ = "0.1.0"

APP_NAME = "g7t Tools"

DEFAULT_WIDTH = 900
DEFAULT_HEIGHT = 600
MIN_WIDTH = 500
MIN_HEIGHT = 350


class G7tToolsApp(tk.Tk):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} v{__version__}")
        self.minsize(MIN_WIDTH, MIN_HEIGHT)
        self._center_window(DEFAULT_WIDTH, DEFAULT_HEIGHT)
        self._build_ui()

    def _center_window(self, width, height):
        """Size the window and place it in the middle of the screen."""
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = max((screen_w - width) // 2, 0)
        y = max((screen_h - height) // 2, 0)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self):
        """Create the window contents."""
        # Main content area
        self.content = ttk.Frame(self, padding=20)
        self.content.pack(fill="both", expand=True)

        ttk.Label(
            self.content,
            text=APP_NAME,
            font=("Segoe UI", 20, "bold"),
        ).pack(pady=(40, 10))

        # Status bar
        self.status_var = tk.StringVar(value=f"Version {__version__}")
        ttk.Label(
            self,
            textvariable=self.status_var,
            relief="sunken",
            anchor="w",
            padding=(6, 2),
        ).pack(side="bottom", fill="x")


def main():
    app = G7tToolsApp()
    app.mainloop()


if __name__ == "__main__":
    main()
