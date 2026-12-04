import tkinter as tk
from tkinter import ttk

from ui.filter_box import FilterBox
from ui.style import PAPER


class GameListPanel(ttk.Frame):
    """Search box, dropdown filters and the game tree (one column per filter)."""

    def __init__(self, parent, games, on_select, on_activate):
        super().__init__(parent, padding=6)
        self.games = games
        self._by_id = {g.id: g for g in games}
        self._on_select = on_select
        self._on_activate = on_activate
        self._build()
        self._fill_filters()
        self.refresh()

    def _build(self):
        self.search = tk.StringVar()
        self.search.trace_add("write", lambda *_: self.refresh())
        # Search, the dropdown filters and Clear share one row.
        row = ttk.Frame(self)
        row.pack(fill="x", pady=(0, 6))
        ttk.Label(row, text="Search:").grid(row=0, column=0)
        ttk.Entry(row, textvariable=self.search).grid(row=0, column=1, sticky="ew", padx=(4, 0))
        row.columnconfigure(1, weight=2)
        self.filters = [
            FilterBox(row, "Genre:", "genre_text", self.refresh, column_width=110),
            FilterBox(row, "Year:", "year_text", self.refresh, width=6,
                      column_width=50, anchor="center"),
            FilterBox(row, "Publisher:", "publisher_text", self.refresh, column_width=130),
            FilterBox(row, "Developer:", "developer_text", self.refresh, column_width=130),
        ]
        for column, box in enumerate(self.filters, start=2):
            box.grid(row=0, column=column, sticky="ew", padx=(10, 0))
            row.columnconfigure(column, weight=0 if box.attribute == "year_text" else 1)
        ttk.Button(row, text="Clear", width=6, command=self.clear_filters).grid(
            row=0, column=len(self.filters) + 2, padx=(10, 0))

        # The count label is packed before the tree so it stays visible at the bottom.
        self.count = ttk.Label(self, anchor="w")
        self.count.pack(side="bottom", fill="x")

        # One list column per filter, so the filtered values are visible in the list.
        self.tree = ttk.Treeview(self, columns=[f.attribute for f in self.filters],
                                 selectmode="browse")
        self.tree.heading("#0", text="Name")
        self.tree.column("#0", width=260)
        for f in self.filters:
            self.tree.heading(f.attribute, text=f.title)
            self.tree.column(f.attribute, width=f.column_width, anchor=f.column_anchor)
        sb = ttk.Scrollbar(self, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self.notify_selection())
        self.tree.bind("<Double-1>", self._double_click)
        self.empty = ttk.Label(self.tree, background=PAPER,
                               text="No games match. Clear the filters to see all games.")

    def clear_filters(self):
        """Empty the search box and set every dropdown back to (all)."""
        for box in self.filters:
            box.reset()
        self.search.set("")  # triggers the refresh when the text changed
        self.refresh()

    def _fill_filters(self):
        for box in self.filters:
            box.fill(self.games)

    def reload(self, games):
        """Replace the game data, keeping the filters and the selected game."""
        keep = self.selected()
        self.games = games
        self._by_id = {g.id: g for g in games}
        self._fill_filters()
        self.refresh()
        if keep and str(keep.id) in self.tree.get_children():
            self.tree.selection_set(str(keep.id))
            self.notify_selection()  # re-read the files of the selected game

    def refresh(self):
        q = self.search.get().strip().casefold()
        had_selection = self.selected() is not None
        self.tree.delete(*self.tree.get_children())
        n = 0
        for g in self.games:
            if q and q not in g.name.casefold():
                continue
            if not all(box.matches(g) for box in self.filters):
                continue
            self.tree.insert("", "end", iid=str(g.id), text=g.name,
                             values=[f.value(g) for f in self.filters])
            n += 1
        self.count.configure(text=f"{n} of {len(self.games)} games")
        if n == 0 and self.games:
            self.empty.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self.empty.place_forget()
        if had_selection and self.selected() is None:
            self._on_select(None)  # the selected game was filtered out

    def selected(self):
        sel = self.tree.selection()
        return self._by_id[int(sel[0])] if sel else None

    def notify_selection(self):
        self._on_select(self.selected())  # None when nothing is selected

    def _double_click(self, event):
        # Only react to double-clicks on a game row, not on headings or empty space.
        row = self.tree.identify_row(event.y)
        if row and self.tree.identify_region(event.x, event.y) != "heading":
            self.tree.selection_set(row)
            self.notify_selection()  # make sure the clicked row is the current game
            self._on_activate(self._by_id[int(row)])
