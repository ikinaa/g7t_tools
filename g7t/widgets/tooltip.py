"""Small hover tooltips for widgets."""

import tkinter as tk

DELAY_MS = 500


class Tooltip:
    """Show `text` in a small popup while the mouse rests on `widget`."""

    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self._after_id = None
        self._popup = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, event=None):
        self._cancel()
        self._after_id = self.widget.after(DELAY_MS, self._show)

    def _cancel(self):
        if self._after_id is not None:
            self.widget.after_cancel(self._after_id)
            self._after_id = None

    def _show(self):
        self._after_id = None
        if self._popup is not None or not self.widget.winfo_exists():
            return
        x = self.widget.winfo_rootx() + 10
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self._popup = tk.Toplevel(self.widget)
        self._popup.wm_overrideredirect(True)
        self._popup.wm_geometry(f"+{x}+{y}")
        tk.Label(self._popup, text=self.text, background="#ffffe0", relief="solid",
                 borderwidth=1, padx=5, pady=2, justify="left").pack()

    def _hide(self, event=None):
        self._cancel()
        if self._popup is not None:
            self._popup.destroy()
            self._popup = None
