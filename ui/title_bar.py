import tkinter as tk
from tkinter import font as tkfont

from ui.style import INK, PAPER


class TitleBar(tk.Canvas):
    """Striped GEM window title bar."""

    def __init__(self, parent):
        self.font = tkfont.nametofont("TkDefaultFont").copy()
        self.font.configure(size=16, weight="bold")
        super().__init__(parent, height=self.font.metrics("linespace") + 8, background=PAPER,
                         highlightthickness=0)
        self.text = ""
        self.bind("<Configure>", lambda _e: self._draw())

    def set(self, text):
        self.text = text
        self._draw()

    def _draw(self):
        w, h = self.winfo_width(), int(self.cget("height"))
        self.delete("all")
        for y in range(3, h - 2, 3):
            self.create_line(3, y, w - 3, y, fill=INK)
        label = self.create_text(w // 2, h // 2, text=self.text, font=self.font, fill=INK)
        x0, _, x1, _ = self.bbox(label) or (0, 0, 0, 0)
        self.tag_raise(label, self.create_rectangle(x0 - 10, 0, x1 + 10, h, fill=PAPER, outline=""))
        self.create_rectangle(0, 0, w - 1, h - 1, outline=INK)
