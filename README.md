# GamebaseST Browser and Player

GamebaseST Browser and Player is a desktop browser and player for the **GameBase ST** collection of Atari ST games. It converts the GameBase ST database from your source zips into `atarist.sqlite3`, shows each game's metadata, screenshot, cover, music and extras (manuals, maps, hints, box scans…), and launches games in the [Hatari](https://hatari.tuxfamily.org/) emulator with one click.

The app does not ship the game files or the database. You supply the GameBase ST source zips, and the app extracts them into a `data/` folder.

## What the app does

- **Browse and filter** the game list by year, publisher, genre and more, using the dropdown filters.
- **Game details**: the *Info* tab (publisher, developer, programmer, artist, musician, genre, language, players, rating, controls, version…), the *Notes* tab (comments and memo) and the *Extras* tab (manuals, maps, solutions, reviews and so on, with missing files marked).
- **Preview**: switch between the in-game screenshot and the front cover (a generated cover, or the front box scan).
- **Action buttons**: a *Screenshot* / *Cover* switch under the preview, *Launch in Hatari*, *Show file* (show the zip in Finder/Explorer) and *Create standalone app…*.
- **Launch in Hatari**: extracts the game's disk image(s) (`.st`, `.msa`, `.stx`, `.dim`, `.ipf`, `.ctr`, `.raw`) from its zip into `data/cache/run/<id>`, then starts Hatari as an Atari ST with 1 MB of RAM and the TOS image in `data/hatari/tos.img`. It runs fullscreen on a TV monitor, and if the zip holds two disks they are loaded as drives A and B.

## Screenshots

**About**

![About window](images/screenshots/screenshot-5.jpg)

**Main window with the filter dropdowns**

![Main window with the filter dropdowns](images/screenshots/screenshot-1.jpg)

**Searching and selecting a game**

![Game selected, showing its screenshot and info](images/screenshots/screenshot-2.jpg)

**Settings**

![Settings window](images/screenshots/screenshot-3.jpg)

**Help**

![Help window](images/screenshots/screenshot-4.jpg)

**Populate folders**

![Populate folders window](images/screenshots/screenshot-6.jpg)

## Using the app

- **Search**: type in the *Search* field above the list to filter games by name as you type. Click **Clear** to empty the field and show all games again.
- **Filters**: the dropdowns next to the search box narrow the list by year, publisher, genre and more. They combine with the search text.
- **Selecting a game**: click a game in the list to see its screenshot, details and extras. Buttons are greyed out when the matching file is missing.
- **Launching a game**: select it and click **Launch in Hatari**, or double-click it in the list. Hatari must be installed (see *Settings*), and the game's zip must be present in the data folder.
- **Create standalone app…**: bundles the selected game into an app for the operating system you are running, with Hatari, a TOS image (you choose EmuTOS or your own original TOS, after a copyright notice that makes you fully responsible for what you share), the game's disk image(s), your joystick settings, and the game's screenshot as a splash screen and icon. macOS gives `<Game>.app`; Windows and Linux give a `<Game>` folder with the executable in it (zip it to share). Game saves are kept in the user's data folder (`~/Library/Application Support`, `%APPDATA%` or `~/.local/share`). Requirements: [PyInstaller](https://pyinstaller.org/) (`pip install pyinstaller pillow`) in the Python that runs GamebaseST; it cannot cross-compile, so build on the OS you are targeting. EmuTOS is taken from your Hatari install (the free image shipped with Hatari for macOS and Windows) or from `data/hatari/emutos.img`; your own `data/hatari/tos.img` is only bundled if you pick it in the dialog. On macOS the app is ad-hoc signed, so on another Mac the first launch needs right-click → Open. On Linux only the `hatari` binary is bundled, so the target needs SDL2 installed.
- **Menus**: **Gamebase > Populate folders…** extracts the source zips, and **Options > Settings…** configures the controller, Hatari and data folder. Close the window to quit.

## Requirements

- Python 3 with Tk (the standard `tkinter`)
- [access-parser](https://github.com/ClarotyICS/access_parser) to read the database,
- [Pillow](https://python-pillow.org/) and [PyInstaller](https://pyinstaller.org/) (`pip install -r requirements.txt`). PyInstaller is only needed for *Create standalone app…* and for building the app.
- [Hatari](https://hatari.tuxfamily.org/) to launch games. Browsing works without it.
- A TOS image saved as `data/hatari/tos.img`. The repository does not include one, because TOS is copyrighted: supply your own dump of an Atari ST ROM, or use the free [EmuTOS](https://emutos.sourceforge.io/). **TOS 1.04 (Rev. 2) is recommended** for the best game compatibility. The `data/hatari/atari_keys` Hatari config is included.

Run the app:

```sh
python gamebaseST.py
```

## Where the files are

When you run from source, or use the Windows or Linux download, `config.json`, `atarist.sqlite3`, `sources/` and `data/` are next to the app. Below, "next to the app" means this folder.

The macOS app keeps them in `~/Library/Application Support/GamebaseST` (in Finder: **Go > Go to Folder…**). If it already finds `config.json` or `atarist.sqlite3` next to the app, it keeps using that folder. You can choose other data and sources folders in the *Populate folders* window; the database and `config.json` stay put. Put `tos.img` in the `hatari/` folder inside your data folder. macOS may ask permission for a data folder in Documents, Desktop, Downloads or on an external drive.

## Populating the folders

The app finds files under a **data folder** (default `./data` next to the app). Its layout is:

```
data/
├── games/              game zips        (ST/, Automation/, DBUG/)
├── screenshots/        in-game screenshots
├── music/              MOD, MP3, SNDH, Sc68, YM
├── extras/             manuals, maps, hints, reviews, box scans…
├── extras_runnable/    extras that can run in the emulator (HardDisk, HDOLD, STX)
├── covers/             generated front covers ({GA_Id}.jpg)
├── cache/              temporary disk images created at launch
└── hatari/             tos.img, atari_keys (and hatari.exe on Windows)
```

### 1. Get the source zips

**Tested database version:** the app is tested with `Atari ST(Update#2).zip` (`Atari ST.mdb` dated 29 October 2022). Other versions are converted too, with a warning that some details may be missing.

The app does not include the game files, so you must download them first. At minimum you need the database zip (the one holding `Atari ST.mdb`, such as `Atari ST(Update#2).zip`) and `GAMES-ST.zip` (the games); `Screenshots (all).zip`, `MUSIC.zip` and the `Extras` zips are optional but fill in the previews and extras. Download the GameBase ST zips from the GameBase ST project on the AtariAge forum: <https://forums.atariage.com/topic/320777-gamebase-st/>. All credit for the GameBase ST data and files goes to that project and its contributors.

Put them in the **sources folder** (default `./sources`):

| Zip | Extracted to |
| --- | --- |
| `Atari ST(...).zip` (any zip holding `Atari ST.mdb`) | converted to `atarist.sqlite3` next to the app |
| `GAMES-ST.zip` | `data/games/ST` |
| `GAMES-Automation.zip` | `data/games/Automation` |
| `GAMES-DBUG.zip` | `data/games/DBUG` |
| `Screenshots (all).zip` | `data/screenshots` |
| `MUSIC.zip` | `data/music` |
| `Extras.zip` | `data/extras` |
| `Extras-Instructions.zip` | `data/extras` |
| `Extras-HardDisk.zip` | `data/extras_runnable/HardDisk` |
| `EXTRAS-HDOLD.zip` | `data/extras_runnable/HDOLD` |
| `EXTRAS-stx(oldpack).zip` | `data/extras_runnable/STX` |

The database is converted once, and again only when the zip holds a different version; the previous one is kept as `atarist.sqlite3.bak`. A version that has not been tested is still converted, with a warning. Maintainers can check a new release with `python tools/verify_mdb.py "Atari ST.mdb"` (needs mdbtools).

You don't need every file zip. Missing ones are skipped, and the related files show up as missing in the app.

### 2. Extract them

**From the app:** choose **Gamebase > Populate folders…**.

1. **Get the source zips**: pick the folder holding them with **Browse…**. The table lists every expected zip as ready, missing or damaged.
2. **Choose the data folder**: keep the default or pick another with **Browse…**.
3. **Extract**: click **Extract zips**. The folders are created as needed and each zip's status updates as it is extracted.

**From the command line:**

```sh
python populate.py --dry-run   # show what would be extracted
python populate.py             # extract
python data_audit.py           # just create the folder tree
```

Re-running is safe. Files that already exist with the same size are skipped, and unsafe zip paths are ignored.

At startup, if the database or the game files are missing, the app opens the *Populate folders* window.

Names are matched case-insensitively and ignore macOS/Windows Unicode differences, so a collection extracted on one OS works on another.

## Settings

Choose **Options > Settings…**. Everything is saved in `config.json` next to the app.

| Setting | What it does |
| --- | --- |
| **Controller** | *Keyboard* maps a joystick onto keys. *Joystick* uses a real gamepad or joystick in Hatari. |
| **Keyboard joystick keys** | Choose the keys for Up, Down, Left, Right and Fire. Click **Set…** and press a key. Defaults: arrow keys and Space. **Defaults** resets them. Your `atari_keys` file is never modified, because a modified copy is written to `data/cache/hatari_run.cfg` at launch. |
| **Hatari executable** | Path to the Hatari executable or `Hatari.app`. If it is empty, the app searches `HATARI_PATH`, the saved setting, `data/hatari/hatari.exe`, your `PATH`, and the usual install locations (`/Applications`, Homebrew, Program Files). |
| **Data folder** | Point the app at a data folder elsewhere, for example on an external drive. If the new folder has no structure or no game files, the app offers to open the *Populate folders* window for it. |



## Building a standalone app

```sh
pip install pyinstaller pillow
python build.py
```

This builds with PyInstaller into `dist/`, and copies `data/hatari` next to the app. The database and the large game data are not bundled. Choose its folder in Settings, or place it next to the app as `data/`.

### Downloads and first launch (code signing)

Each GitHub release has a build for Windows, macOS and Linux, produced by the GitHub Actions workflow in `.github/workflows/build.yml` whenever a release is published. On Windows and Linux, unzip the archive and keep the `data/` folder next to the app. The macOS app can be moved anywhere; see *Where the files are*.

The builds are **not code signed**. Signing needs a paid Apple Developer account (macOS) or a code-signing certificate (Windows), which this hobby project does not have. Your OS will therefore warn you the first time. The app is safe to run if you downloaded it from this repository's releases; the steps below get past the warning:

- **macOS**: the app is ad-hoc signed only, so Gatekeeper says it "cannot be opened because the developer cannot be verified" (or that it is damaged). Right-click (or Control-click) `GamebaseST.app` and choose **Open**, then click **Open** in the dialog. You only need to do this once. If macOS still refuses, open **System Settings → Privacy & Security** and click **Open Anyway**, or run `xattr -dr com.apple.quarantine GamebaseST.app` in Terminal.
- **Windows**: SmartScreen shows "Windows protected your PC". Click **More info**, then **Run anyway**. If the zip was blocked, right-click it, choose **Properties** and tick **Unblock** before extracting.
- **Linux**: make the file executable if needed (`chmod +x GamebaseST`) and run it from a terminal or your file manager. Python and Tk are not needed, but the binary is built on Ubuntu 22.04, so very old distributions may lack a compatible glibc.

The macOS build is for Apple Silicon (arm64) Macs. On an Intel Mac, run from source or build it yourself with `python build.py`.

## Updates

The app can tell you when a newer release is published on [GitHub](https://github.com/dimfilhub/GamebaseST/releases). Once a day, a few seconds after it starts, it asks GitHub for the latest release and, if that is newer than yours, shows a window with **Open download page**, **Skip this version** and **Later**. Nothing is shown when you are up to date or offline.

- **Help > Check for Updates…** checks right away and always answers (a skipped version is shown again here).
- **Help > Check for updates at startup** switches the automatic check off; the choice is kept.
- Only an ordinary request for the project's public releases page is sent: no personal data. Nothing is downloaded or installed; you update by getting the new version yourself.

## Credits

- Game data and files: the GameBase ST project and its contributors (AtariAge forum link above).
- Banner photo: "Atari 1040 ST FM with a monochrome monitor" by Felix Winkelnkemper, CC BY-SA 4.0. See `images/CREDITS.txt`.

## License

The code is released under the [MIT License](LICENSE). The GameBase ST data and the banner photo are covered by their own terms, as described in Credits.
