# Development and maintenance

The source code defines current behavior. See [architecture](architecture.md)
for module responsibilities and [releases](releases.md) for release automation.

## Run from source

Requires Python 3.10 or later with Tkinter. Release tooling and tests use Python
3.12 in CI. Install optional image-format support with the `formats` extra.

Windows:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[formats]"
.venv\Scripts\python.exe -m picpicker
```

macOS/Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[formats]'
.venv/bin/python -m picpicker
```

Linux may require the distribution's Tkinter package. The existing Windows batch
launcher uses `venv/`, while the examples above create `.venv/`.
`python PicPicker.py` remains a compatibility entry point.

## Brand images and screenshots

Brand files live in `assets/`. Do not edit the generated files by hand.

- `assets/icon/picpicker.svg` is the icon master. `picpicker-small.svg` is
  the simplified version for 16, 24 and 32 px. Keep the two in step.
- `assets/make_assets.py` writes the `.png`, `.ico` and `.icns` icons, `banner.png`,
  `social-card.png` and `picpicker/app_icon.py` (the embedded window icon).
  It also refreshes the website's copies in `docs/`: `icon.svg`,
  `apple-touch-icon.png` and `social-card.png`.
- The website is `docs/index.html`, `style.css` and `app.js`, served by GitHub
  Pages from `main` / `/docs`. Preview it with
  `python -m http.server 8765 --bind 127.0.0.1 --directory docs`.
  The tagline and colours are set at the top of the script and in `theme.py`.
- `assets/make_screenshots.py` opens the real app with generated sample photos
  and saves `assets/screenshots/review.png` and `on-this-day.png`.

### Update the icon, banner and social card

1. Edit the SVG masters or the values at the top of `assets/make_assets.py`.
2. Install the generator tools in any Python environment: `pip install PySide6-Essentials Pillow`.
3. Run `python assets/make_assets.py` from the repository root.
4. Upload a changed social card on GitHub: **Settings** > **General** >
   **Social preview** > **Edit** > **Upload an image**, then choose
   `assets/social-card.png`.

### Update the screenshots

**Note:** The script runs on Windows, macOS or Linux (X11). It shows the app window
for a few seconds. On macOS, the app that runs the script needs **Screen Recording**
permission: **System Settings** > **Privacy & Security** > **Screen Recording**.

1. Install the app's dependencies (see [Run from source](#run-from-source)).
2. Run `python assets/make_screenshots.py` from the repository root. The toolbar
   shows the newest git tag. To show a different tag, add `--version v3.1.1`.

## Project structure

```text
PicPicker/
|-- .github/workflows/release.yml # Manual release builds
|-- picpicker/
|   |-- __main__.py       # Application entry point
|   |-- app.py            # Review state and action coordination
|   |-- ui.py             # Tkinter layout and bindings
|   |-- library.py        # Scanning, filtering and sorting
|   |-- media.py          # Decoding, previews and rendering
|   |-- metadata.py       # Dates and formatting
|   |-- cache.py          # SQLite cache and thumbnail cleanup
|   |-- recycle_bin.py    # Windows deletion and restoration
|   |-- app_icon.py       # Embedded window icon (generated)
|   |-- version.py        # Version displayed in the GUI
|   `-- paths.py          # Private runtime paths and legacy migration
|-- data/                 # Private generated cache and thumbnails (ignored)
|-- Meta/                 # Private historical context (ignored)
|-- assets/               # Icon, banner, social card, screenshots and their scripts
|-- docs/
|   `-- architecture.md
|-- tests/
|-- scripts/              # Packaging, version allocation, end-to-end check
|-- PicPicker.py       # Compatibility launcher
|-- PicPicker.bat      # Windows launcher using venv/
|-- pyproject.toml
`-- README.md
```

See [architecture notes](architecture.md) for the module boundaries.
The source code is the authority for current behavior; historical context notes
may describe features or fixes that are absent from the current implementation.

## Private data and Git

Source runs store generated files beside the package in:

- `data/OnThisDay_cache.db`: media paths, dates, sizes, modification timestamps,
  video flags and thumbnail paths.
- `data/thumbnails/`: generated video previews.

At startup, existing caches and thumbnail folders are migrated from the project
root or `Meta/` into `data/`, with the root taking priority. Cached thumbnail
paths are updated. The historical context log stays in `Meta/Context.txt`.
Close other app instances before migration.

Windows builds use `cache/` beside the executable; macOS/Linux builds use
private per-user application storage; see [release instructions](releases.md#downloads).

Git ignores `data/`, `Meta/`, `private/`, `personal/`, legacy caches, databases,
common media formats, logs, local settings, credentials and Python environments.
Put other personal files in `private/` or `personal/`. Brand files in `assets/`
are an explicit public exception. Ignore rules do not remove already tracked
files or erase Git history.

## Metadata and supported media

Photo dates use EXIF `DateTimeOriginal`, read with piexif, then with Pillow for
files piexif can't read (HEIC and PNG). Video dates use ffprobe's `creation_time`.
Both fall back to the earlier of the file's creation and modification times
(`file_date()` in `metadata.py`). Linux gives no creation time, so modification
time is used there. Access time is never used. Video timezone offsets are
stripped rather than converted to local time.

Cached dates are reused while modification timestamps remain unchanged. When the
way dates are read changes, raise `DATE_RULES_VERSION` in `cache.py`. The next
launch then marks every saved date to be read again once.

The scanner recognises JPEG, PNG, GIF, BMP, WebP, TIFF, HEIC/HEIF, common RAW
extensions (CR2, CR3, NEF, ARW, DNG, ORF, RAW), ICO, JFIF and PNM-family images.
SVG files are discovered, but the app has no SVG renderer, so they may fail to load.
RAW and HEIC decoding depends on the optional libraries and the individual file.

Video extensions include MP4, MOV, AVI, MKV, WMV, FLV, WebM, M4V, MPG, MPEG, 3GP,
M2TS, MTS, TS, VOB and OGV. Playback compatibility depends on the external player.

## Limitations and troubleshooting

- Folder scans and scan-time metadata extraction run in a cancellable background
  worker. Closing the window cancels the scan and stops running media tools.
  Display-time image decoding still runs on the UI thread, so large RAW files can
  temporarily delay interaction while their preview loads.
- There is no active date picker, rotation, favourites, duplicate detection,
  batch review or saved review position.
- Sorting and navigation retain their existing behavior; the refactor did not
  implement historical proposals for a unified folder-based sort.
- If RAW or HEIC decoding fails, check that the `formats` extra is installed.
- If video previews fail, check `ffmpeg -version` and `ffprobe -version`.
- If dates look wrong, check the source metadata, then the file's creation and
  modification dates.
- To rebuild the cache, close the app and remove `data/OnThisDay_cache.db`.
  Previews can also be regenerated by removing `data/thumbnails/`.

## Validation

```powershell
python -B -m unittest discover -s tests -v
```

Storage tests use synthetic temporary files to check legacy migration,
thumbnail-path updates, repeat runs, existing destinations and active-cache
sidecars. They do not open personal media or exercise the GUI.

The end-to-end check opens the real window from source and drives it on made-up
sample photos in a new temporary folder. It checks scanning, name order,
Subfolders, Keep, Delete, Undo (Windows), On This Day and date order, and reads
the result on disk after each step. It uses its own temporary data folder.

```powershell
python scripts/check_e2e.py
```

On macOS and Linux it sends one 4 x 4 px sample photo to the Trash, because
those systems have no Undo. Run it on each system before a release.

