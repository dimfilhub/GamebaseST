import queue
import webbrowser
import threading
import tkinter as tk
from tkinter import filedialog, ttk

from data_audit import DataAudit
from mdb_database import TESTED_VERSION, DatabaseError, find_mdb, update_database
from ui.style import BACKGROUND_COLOR, ERROR_COLOR, DefaultButton
from populate import Populator
from repository import GameRepository


SOURCES_URL = "https://forums.atariage.com/topic/320777-gamebase-st/"
SOURCES_CREDIT = ("Download them from the GameBase ST project on the AtariAge forum. All credit for "
                  "the data and files goes to that project and its contributors.")
REQUIRED = "GAMES-ST.zip"
CONTENTS = {  # what the user gets from each zip in Populator.plan
    "GAMES-ST.zip": "Games", "GAMES-Automation.zip": "Automation compilations",
    "GAMES-DBUG.zip": "D-Bug compilations", "Screenshots (all).zip": "Screenshots",
    "MUSIC.zip": "Music", "Extras.zip": "Maps, box scans and other extras",
    "Extras-Instructions.zip": "Instructions", "Extras-HardDisk.zip": "Hard disk versions",
    "EXTRAS-HDOLD.zip": "Older hard disk versions", "EXTRAS-stx(oldpack).zip": "STX disk images",
}


class PopulateDialog(tk.Toplevel):
    """Three steps: get the source zips, choose the data folder, extract."""

    def __init__(self, parent, layout, repo, on_populated=None):
        super().__init__(parent)
        self.title("Populate folders")
        self.configure(background=BACKGROUND_COLOR)
        self.geometry("720x680")
        self.minsize(620, 560)
        self.transient(parent)
        self.layout, self.repo = layout, repo
        self.on_populated = on_populated
        self.events = queue.Queue()  # (callable, args) from the worker thread
        self.busy = False
        self.found = []
        self.mdb = None  # (zip path, member) of the game database in the sources

        body = ttk.Frame(self, padding=12)
        body.pack(fill="both", expand=True)
        # Steps 2 and 3 are packed from the bottom first, so a small window shrinks only the table.
        bottom = ttk.Frame(body)
        bottom.pack(side="bottom", fill="x")

        self._heading(body, "1. Get the source zips")
        ttk.Label(body, text=SOURCES_CREDIT, wraplength=680, justify="left").pack(anchor="w")
        link = ttk.Label(body, text=SOURCES_URL, foreground="#0645ad", cursor="hand2")
        link.pack(anchor="w", pady=(0, 6))
        link.bind("<Button-1>", lambda _e: webbrowser.open(SOURCES_URL))
        ttk.Label(body, text=f"The app is tested with {TESTED_VERSION}.", wraplength=680,
                  justify="left").pack(anchor="w", pady=(0, 6))
        self.sources_var = tk.StringVar(self)
        self.sources_btn = self._folder_row(body, "Zips are in", self.sources_var, self.choose_sources)
        self.summary = ttk.Label(body)
        self.summary.pack(side="bottom", anchor="w", pady=(2, 0))
        self.table = ttk.Treeview(body, columns=("zip", "status"), selectmode="none", height=11)
        for column, text, width in (("#0", "Contents", 230), ("zip", "Zip file", 200),
                                    ("status", "Status", 220)):
            self.table.heading(column, text=text, anchor="w")
            self.table.column(column, width=width)
        self.table.tag_configure("problem", foreground=ERROR_COLOR)
        self.table.pack(fill="both", expand=True, pady=(6, 0))

        self._heading(bottom, "2. Choose the data folder")
        self.data_var = tk.StringVar(self)
        self.data_btn = self._folder_row(bottom, "Extract into", self.data_var, self.choose_data)
        ttk.Label(bottom, text="The app reads games from this folder from now on.").pack(anchor="w")

        self._heading(bottom, "3. Extract")
        self.extract_btn = DefaultButton(bottom, text="Extract zips", command=self.populate)
        self.extract_btn.pack(anchor="w")
        self.status = ttk.Label(bottom, wraplength=680, justify="left")
        self.status.pack(anchor="w", pady=(6, 0))
        ttk.Button(bottom, text="Close", command=self.destroy).pack(side="right")

        self.bind("<Escape>", lambda _e: self.destroy())
        self.after(100, self._drain)
        self.report_sources()
        self._report_data()

    @staticmethod
    def _heading(parent, text):
        ttk.Label(parent, text=text, font=("Helvetica", 15, "bold")).pack(anchor="w", pady=(8, 4))

    @staticmethod
    def _folder_row(parent, label, var, pick):
        row = ttk.Frame(parent)
        row.pack(fill="x")
        ttk.Label(row, text=label, width=12).pack(side="left")
        button = ttk.Button(row, text="Browse…", command=pick)
        button.pack(side="right")
        ttk.Entry(row, textvariable=var, state="readonly").pack(side="left", fill="x", expand=True,
                                                                padx=(0, 6))
        return button

    def choose_data(self):
        d = filedialog.askdirectory(parent=self, title="Where should the data folder be?",
                                    initialdir=self.layout.data.parent, mustexist=False)
        if d:
            self.layout.set_data(d)
            self._report_data()
            if self.on_populated:
                self.on_populated()  # the files the app shows come from the new folder

    def choose_sources(self):
        d = filedialog.askdirectory(parent=self, title="Folder containing the source zips",
                                    initialdir=self.layout.sources, mustexist=True)
        if d:
            self.layout.set_sources(d)
            self.report_sources()

    def report_sources(self):
        self.sources_var.set(str(self.layout.sources))
        populator = Populator(self.layout)
        self.found, _missing, broken, extra = populator.check_sources()
        self.table.delete(*self.table.get_children())
        self.mdb = find_mdb(self.layout.sources, skip=populator.plan)
        if self.mdb:
            extra = [n for n in extra if n != self.mdb[0].name]
            zip_name, status, problem = self.mdb[0].name, "Ready to convert", False
        elif self.layout.db_path.is_file():
            zip_name, status, problem = "Atari ST….zip", "Already installed", False
        else:
            zip_name, status, problem = "Atari ST….zip", "Missing (needed to play)", True
        self.table.insert("", "end", iid="database", text="Game database",
                          values=(zip_name, status), tags=("problem",) if problem else ())
        for name in populator.plan:
            if name in self.found:
                status, problem = "Ready to extract", False
            elif name in broken:
                status, problem = "Damaged, download again", True
            elif name == REQUIRED:
                status, problem = "Missing (needed to play)", True
            else:
                status, problem = "Missing (optional)", False
            self.table.insert("", "end", iid=name, text=CONTENTS.get(name, name),
                              values=(name, status), tags=("problem",) if problem else ())
        summary = (f"{len(self.found) + bool(self.mdb)} of {len(populator.plan) + 1} "
                   "zips ready.")
        if extra:
            summary += f" Ignored: {', '.join(extra)}"
        self.summary.configure(text=summary)
        self.extract_btn.set_enabled(bool(self.found or self.mdb) and not self.busy)

    def _report_data(self):
        self.data_var.set(str(self.layout.data))
        has_games = any(p.is_file() for p in self.layout.games.rglob("*"))
        self.status.configure(text="This folder already has games. Extracting again adds only "
                              "new or changed files." if has_games else
                              "This folder has no games yet.")

    def _set_status(self, name, text, problem=False):
        self.table.set(name, "status", text)
        self.table.item(name, tags=("problem",) if problem else ())
        self.table.see(name)

    def _set_busy(self, busy):
        self.busy = busy
        for button in (self.sources_btn, self.data_btn):
            button.state(["disabled" if busy else "!disabled"])
        self.extract_btn.set_enabled(not busy and bool(self.found or self.mdb))

    def _drain(self):
        while not self.events.empty():
            call, args = self.events.get()
            call(*args)
        self.after(100, self._drain)

    def _finish(self, text):
        self._set_busy(False)
        self.status.configure(text=text)
        if self.on_populated:
            self.on_populated()

    def _convert_database(self):
        """Returns the text to add to the final message. Runs on the Tk thread (about a second),
        because the app's database connection belongs to it."""
        self._set_status("database", "Converting…")
        self.update_idletasks()
        try:
            changed, tested = update_database(self.repo, *self.mdb)
        except DatabaseError as e:
            self._set_status("database", "Failed", True)
            kept = " The previous database is still in use." if self.repo.conn else ""
            return f" The database could not be converted: {e}.{kept}"
        self._set_status("database", "Done" if changed else "Already up to date")
        if changed and self.on_populated:
            self.on_populated()
        return "" if tested else (" This database version has not been tested. "
                                  "Some details may be missing.")

    def populate(self):
        self._set_busy(True)
        self.status.configure(text="Extracting. This can take several minutes.")
        names = list(self.found)
        note = self._convert_database() if self.mdb else ""

        def post(call, *args):
            self.events.put((call, args))

        def work():
            warnings, failed = [], 0
            try:
                repo = GameRepository(self.layout.db_path)  # SQLite objects stay in their thread
                try:
                    DataAudit(self.layout, repo).make_folders()
                finally:
                    repo.close()
                populator = Populator(self.layout, log=warnings.append)
                for name in names:
                    post(self._set_status, name, "Extracting…")
                    try:
                        new, same = populator.extract(self.layout.sources / name,
                                                      *populator.plan[name])
                    except Exception as e:  # one bad zip must not stop the others
                        failed += 1
                        post(self._set_status, name, f"Failed: {e}", True)
                    else:
                        post(self._set_status, name, f"Done: {new} added, {same} already there")
                text = f"Finished, but {failed} zip(s) failed." if failed else "Finished."
                if warnings:
                    text += f" Skipped {len(warnings)} unsafe file path(s)."
            except Exception as e:  # report in the window instead of dying silently
                text = f"Could not extract: {e}"
            post(self._finish, text + note)

        threading.Thread(target=work, daemon=True).start()
