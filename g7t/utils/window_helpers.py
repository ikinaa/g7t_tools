"""Helpers for positioning and sizing tkinter windows."""


def center_on_screen(window, width, height):
    """Size a window and place it in the middle of the screen."""
    screen_w = window.winfo_screenwidth()
    screen_h = window.winfo_screenheight()
    x = max((screen_w - width) // 2, 0)
    y = max((screen_h - height) // 2, 0)
    window.geometry(f"{width}x{height}+{x}+{y}")
