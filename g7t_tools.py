"""
g7t Tools - a windowed desktop toolbox.

Run with:
    python g7t_tools.py

Uses only the Python standard library (tkinter).
The application code lives in the `g7t` package; this file is only the entry point.
"""

from g7t.windows import MainWindow


def main():
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
