import tkinter as tk
from tkinter import ttk

from ui.style import DefaultButton


class ActionButtons(ttk.Frame):
    """View switch and game actions under the preview. `commands` maps button key -> callable."""

    def __init__(self, parent, commands):
        super().__init__(parent)
        self.view = tk.StringVar(self)  # "shot", "cover" or "" (another image)
        self.buttons = {}

        views = ttk.Frame(self)
        views.pack(fill="x")
        views.columnconfigure((0, 1), weight=1, uniform="views")
        for column, (key, text) in enumerate((("shot", "Screenshot"), ("cover", "Cover"))):
            b = ttk.Radiobutton(views, text=text, value=key, variable=self.view,
                                style="Segment.Toolbutton", command=commands[key])
            b.grid(row=0, column=column, sticky="ew")
            self.buttons[key] = b

        self._launch = DefaultButton(self, text="Launch in Hatari", command=commands["launch"])
        self._launch.pack(fill="x", pady=6)
        self.buttons["launch"] = self._launch.button

        row = ttk.Frame(self)
        row.pack(fill="x")
        row.columnconfigure((0, 1), weight=1, uniform="actions")
        for column, (key, text) in enumerate((("game", "Show file"),
                                              ("standalone", "Create standalone app…"))):
            b = ttk.Button(row, text=text, command=commands[key])
            b.grid(row=0, column=column, sticky="ew", padx=(0, 3) if column == 0 else (3, 0))
            self.buttons[key] = b

    def set_enabled(self, **states):
        for key, enabled in states.items():
            if key == "launch":
                self._launch.set_enabled(enabled)
            else:
                self.buttons[key].state(["!disabled" if enabled else "disabled"])
