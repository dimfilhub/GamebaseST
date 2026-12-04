import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from assets import GameAssets, exists
from config import Config
from data_audit import DataAudit
from data_layout import RESOURCE_ROOT, DataLayout
from hatari import DiskPreparer, HatariLauncher, HatariLocator, LaunchError
from repository import GameRepository
from standalone import StandaloneBuilder, StandaloneError
from system import OperatingSystem
from text import clean
from ui.about_dialog import AboutDialog
from ui.action_buttons import ActionButtons
from ui.game_list_panel import GameListPanel
from ui.help_dialog import HelpDialog
from ui.image_preview import PLACEHOLDER_CREDIT, ImagePreview
from ui.info_tabs import InfoTabs
from ui.populate_dialog import PopulateDialog
from ui.settings_dialog import SettingsDialog
from ui.standalone_dialog import StandaloneDialog
from ui.style import BACKGROUND_COLOR, AppStyle
from ui.title_bar import TitleBar
from update_check import UpdateChecker

APP_NAME = "GamebaseST Browser and Player"
APP_VERSION = "1.2.0"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".bmp"}


class App(tk.Tk):
    """Main window: wires the panels to the services."""

    def __init__(self, layout=None):
        super().__init__()
        self.title(f"{APP_NAME} {APP_VERSION} © DimFil 2026")
        self._set_window_icon()
        self._maximize()

        self.layout = layout or DataLayout()
        self.repo = GameRepository(self.layout.db_path)
        self.assets = GameAssets(self.layout, self.repo)
        self.os = OperatingSystem()
        self.locator = HatariLocator(self.layout, Config(self.layout.config_file))
        self.settings = Config(self.layout.config_file)
        self.launcher = HatariLauncher(self.layout, DiskPreparer(self.layout), self.settings)
        self.standalone = StandaloneBuilder(self.layout, DiskPreparer(self.layout), self.settings)
        self.building = False  # a standalone app is being built in the background
        self.current = None  # currently selected Game

        AppStyle(self).apply()
        self._build_ui()
        self.updater = UpdateChecker(self, APP_NAME, APP_VERSION, self.settings.get, self.settings.set,
                                     background=BACKGROUND_COLOR)
        self._build_menu()
        self.updater.check_at_startup()
        self.after(200, self._check_data)

    def _set_window_icon(self):
        try:
            from PIL import Image, ImageTk
            with Image.open(RESOURCE_ROOT / "images" / "icon.png") as im:
                self._icon = ImageTk.PhotoImage(im.resize((256, 256), Image.LANCZOS))
            self.iconphoto(True, self._icon)
        except (OSError, tk.TclError, ImportError):
            pass  # a missing icon is not worth stopping for

    def _check_data(self):
        try:
            empty = DataAudit(self.layout, self.repo).needs_populating()
        except OSError as e:
            messagebox.showwarning("Data folder", f"Cannot create the data folders under:\n"
                                   f"{self.layout.data}\n\n{e}", parent=self)
            return
        if empty:
            self.open_populate()

    def _maximize(self):
        """Fill the available screen area (menu bar / taskbar excluded), not true fullscreen."""
        self.geometry(f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0")
        for apply in (lambda: self.state("zoomed"),
                      lambda: self.attributes("-zoomed", True)):
            try:
                apply()
                return
            except tk.TclError:
                continue

    def _build_menu(self):
        menubar = tk.Menu(self)
        data = tk.Menu(menubar, tearoff=False)
        data.add_command(label="Populate folders…", command=self.open_populate)
        menubar.add_cascade(label="Gamebase", menu=data)
        options = tk.Menu(menubar, tearoff=False)
        options.add_command(label="Settings…", command=self.open_settings)
        menubar.add_cascade(label="Options", menu=options)
        help_menu = tk.Menu(menubar, tearoff=False)
        help_menu.add_command(label=f"{APP_NAME} Help", command=self.open_help)
        help_menu.add_command(label=f"About {APP_NAME}…", command=self.open_about)
        self.updater.add_menu_items(help_menu)
        menubar.add_cascade(label="Help", menu=help_menu)
        self.config(menu=menubar)
        # macOS: the app-menu "About" item calls this command instead of the bare system panel
        self.createcommand("tkAboutDialog", self.open_about)

    def open_help(self):
        HelpDialog(self, APP_NAME)

    def open_about(self):
        AboutDialog(self, APP_NAME, APP_VERSION)

    def open_settings(self):
        SettingsDialog(self, self.layout, self.settings, on_data_changed=self.refresh_games,
                       on_populate=self.open_populate, locator=self.locator)

    def open_populate(self):
        PopulateDialog(self, self.layout, self.repo, on_populated=self.refresh_games)

    def refresh_games(self):
        self.game_list.reload(self.repo.list_games())

    def _build_ui(self):
        paned = ttk.PanedWindow(self, orient="vertical")
        paned.pack(fill="both", expand=True)

        self.game_list = GameListPanel(paned, self.repo.list_games(),
                                       on_select=self.on_select, on_activate=self.launch)
        paned.add(self.game_list, weight=1)

        # Below the list: preview + actions on the left, game info window on the right.
        bottom = ttk.Frame(paned, padding=6)
        paned.add(bottom, weight=0)
        left = ttk.Frame(bottom)
        left.pack(side="left", anchor="n", padx=(0, 8))
        self.preview = ImagePreview(left)
        self.preview.pack()
        self.buttons = ActionButtons(left, {
            "shot": self.show_screenshot, "cover": self.show_cover,
            "game": self.reveal_game,
            "launch": self.launch, "standalone": self.create_standalone,
        })
        self.buttons.pack(fill="x")

        info = ttk.Frame(bottom)
        info.pack(side="left", fill="both", expand=True)
        self.title_bar = TitleBar(info)
        self.title_bar.pack(fill="x", pady=(0, 4))
        self.tabs = InfoTabs(info, on_extra_select=self.on_extra_select,
                             on_extra_open=self.os.open)
        self.tabs.pack(fill="both", expand=True)

        self._show_nothing()
        self._paned, self._bottom = paned, bottom
        self.bind("<Configure>", lambda e: e.widget is self and self._fit_preview())
        self.after(150, self._fit_preview)  # the first Configure only reports a 1x1 window

    def _fit_preview(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w > 100 and h > 100 and self.preview.fit_to_window(w, h):
            # Bottom section keeps the height it needs; the list takes the rest.
            self.after_idle(self._place_sash)

    def _place_sash(self):
        self.update_idletasks()  # the new preview size must reach reqheight first
        sash = 8  # the sash takes its height out of the bottom pane
        self._paned.sashpos(0, max(200, self._paned.winfo_height() - self._bottom.winfo_reqheight() - sash))

    # ---------- selection ----------
    def on_select(self, game):
        self.current = game
        if game is None:
            self._show_nothing()
            return
        details = self.repo.details(game.id)
        self.title_bar.set(game.name)
        self.tabs.show_game(game, details, self.assets)
        has_zip = exists(self.assets.game_file(game))
        has_shot = exists(self.assets.screenshot(game))
        cover = self.assets.cover(game)
        self.buttons.set_enabled(game=has_zip, launch=has_zip, shot=has_shot,
                                 cover=bool(cover), standalone=has_zip and not self.building)
        # Screenshot is the default; fall back to the cover when there is none.
        if has_shot or not cover:
            self.show_screenshot()
        else:
            self.show_cover()

    def _show_nothing(self):
        """No game selected: empty the panels and show the Atari ST photo with its credit."""
        self.current = None
        self.title_bar.set("GamebaseST")
        self.buttons.view.set("")
        self.tabs.clear()
        self.tabs.info.set(PLACEHOLDER_CREDIT)
        self.buttons.set_enabled(**{k: False for k in self.buttons.buttons})
        self.preview.show_placeholder()

    # ---------- images ----------
    def show_cover(self):
        self.buttons.view.set("cover")
        self.preview.show(self.assets.cover(self.current) if self.current else None)

    def show_screenshot(self):
        self.buttons.view.set("shot")
        self.preview.show(self.assets.screenshot(self.current) if self.current else None,
                          pixel_art=True)

    def on_extra_select(self, path):
        if path.suffix.lower() in IMAGE_EXTS:
            self.buttons.view.set("")
            self.preview.show(path)

    # ---------- actions ----------
    def reveal_game(self):
        p = self.assets.game_file(self.current) if self.current else None
        if exists(p):
            self.os.reveal(p)

    def choose_hatari(self):
        p = filedialog.askopenfilename(title="Select the Hatari executable (or Hatari.app)")
        if not p:
            # macOS .app bundles are directories; allow picking one via directory dialog
            p = filedialog.askdirectory(title="Select Hatari.app") if self.os.is_mac else ""
        exe = self.locator.remember(p) if p else None
        if p and not exe:
            messagebox.showerror("Hatari", f"Not an executable file:\n{p}")
        return exe

    def launch(self, game=None):
        game = game or self.current
        zp = self.assets.game_file(game) if game else None
        if not exists(zp):
            return
        hatari = self.locator.find() or self.choose_hatari()
        if not hatari:
            return
        try:
            self.launcher.launch(hatari, game, zp, clean(self.repo.file_to_run(game.id)))
        except LaunchError as e:
            messagebox.showerror("Cannot launch", str(e))

    def create_standalone(self):
        """Bundle the selected game with Hatari and EmuTOS into an app for this operating system."""
        game = self.current
        zp = self.assets.game_file(game) if game else None
        if not exists(zp) or self.building:
            return
        hatari = self.locator.find() or self.choose_hatari()
        if not hatari:
            return
        dialog = StandaloneDialog(self, real_available=self.layout.tos_image.is_file())
        self.wait_window(dialog)
        if not dialog.result:
            return
        tos = dialog.result
        dest = filedialog.askdirectory(
            title="Folder for the standalone app", mustexist=True, parent=self,
            initialdir=self.settings.get("standalone_dir") or str(Path.home() / "Desktop"))
        if not dest:
            return
        self.settings.set("standalone_dir", dest)
        target = self.standalone.app_path(dest, game)
        if target.exists() and not messagebox.askyesno(
                "Standalone app", f"{target.name} already exists in this folder. Replace it?"):
            return
        shot, cover = self.assets.screenshot(game), self.assets.cover(game)
        splash = shot if exists(shot) else cover
        file_to_run = clean(self.repo.file_to_run(game.id))
        result = {}

        def work():
            try:
                result["app"] = self.standalone.build(hatari, game, zp, file_to_run, dest,
                                                      splash=splash, icon=cover or splash,
                                                      tos=tos)
            except StandaloneError as e:
                result["error"] = str(e)

        self.building = True
        self.buttons.set_enabled(standalone=False)
        self.config(cursor="watch")
        worker = threading.Thread(target=work, daemon=True)
        worker.start()
        self._await_standalone(worker, result, game)

    def _await_standalone(self, worker, result, game):
        if worker.is_alive():
            self.after(200, self._await_standalone, worker, result, game)
            return
        self.building = False
        self.config(cursor="")
        self.buttons.set_enabled(standalone=self.current is not None
                                 and exists(self.assets.game_file(self.current)))
        if "app" in result:
            messagebox.showinfo("Standalone app", f"Created {result['app'].name}", parent=self)
            self.os.reveal(result["app"])
        else:
            messagebox.showerror("Standalone app", result.get("error", "Unknown error"), parent=self)

    def destroy(self):
        self.repo.close()
        super().destroy()
