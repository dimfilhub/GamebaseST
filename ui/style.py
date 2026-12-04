"""Look of the app, after GEM, the Atari ST desktop: white windows, 1px black borders, inverse selection."""
import tkinter as tk
from tkinter import ttk

BACKGROUND_COLOR = "#b6f5b6"  # same green as atari-compilation-disks
INK = "#000000"
PAPER = "#ffffff"
GREY = "#808080"  # disabled controls
HOVER = "#e4fbe4"
ERROR_COLOR = "#c00024"


class DefaultButton(tk.Frame):
    """The main button of a window: GEM marks it with a thick border."""

    def __init__(self, parent, **options):
        super().__init__(parent, background=INK, padx=2, pady=2)
        self.button = ttk.Button(self, **options)
        self.button.pack(fill="x")

    def set_enabled(self, enabled):
        self.button.state(["!disabled" if enabled else "disabled"])
        self.configure(background=INK if enabled else GREY)


class AppStyle:
    """clam has fixed light colours; the native macOS theme follows system dark mode."""

    def __init__(self, root):
        self.root = root

    def apply(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        self.root.configure(background=BACKGROUND_COLOR)
        # flat black outlines everywhere: light/dark bevel colours match the fill
        style.configure(".", background=BACKGROUND_COLOR, foreground=INK, bordercolor=INK,
                        lightcolor=PAPER, darkcolor=PAPER, focuscolor=INK, troughcolor=BACKGROUND_COLOR)
        style.configure("TLabelframe", lightcolor=BACKGROUND_COLOR, darkcolor=BACKGROUND_COLOR)

        inverse = [("disabled", PAPER), ("pressed", INK), ("selected", INK), ("active", HOVER)]
        text = [("disabled", GREY), ("pressed", PAPER), ("selected", PAPER)]
        for name in ("TButton", "Segment.Toolbutton", "TNotebook.Tab"):
            style.configure(name, background=PAPER, foreground=INK, padding=(10, 4))
            style.map(name, background=inverse, foreground=text, lightcolor=inverse, darkcolor=inverse,
                      bordercolor=[("disabled", GREY)])
        style.configure("Segment.Toolbutton", anchor="center", relief="solid", borderwidth=1)
        style.map("Segment.Toolbutton", relief=[])

        for name in ("TEntry", "TCombobox"):
            style.configure(name, fieldbackground=PAPER, foreground=INK, selectbackground=INK,
                            selectforeground=PAPER)
        # a read-only combobox is not greyed out and shows no text selection
        style.map("TCombobox", fieldbackground=[("readonly", PAPER)],
                  selectbackground=[("readonly", PAPER)], selectforeground=[("readonly", INK)])
        style.configure("TCombobox", background=PAPER, arrowcolor=INK)
        style.configure("TScrollbar", background=PAPER, arrowcolor=INK)

        style.configure("Treeview", background=PAPER, fieldbackground=PAPER, foreground=INK)
        style.map("Treeview", background=[("selected", INK)], foreground=[("selected", PAPER)])
        style.configure("Treeview.Heading", background=PAPER, foreground=INK)
        style.map("Treeview.Heading", background=[("active", HOVER)])

        # tk (non-ttk) widgets: text areas and combobox drop-down lists
        for option, value in (("*Text.background", PAPER), ("*Text.foreground", INK),
                              ("*Text.relief", "solid"), ("*Text.borderWidth", 1),
                              ("*Text.highlightThickness", 0),
                              ("*TCombobox*Listbox.background", PAPER),
                              ("*TCombobox*Listbox.foreground", INK),
                              ("*TCombobox*Listbox.selectBackground", INK),
                              ("*TCombobox*Listbox.selectForeground", PAPER)):
            self.root.option_add(option, value)
