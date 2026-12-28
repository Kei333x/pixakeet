<p align="center">
  <img src="assets/icon.png" width="112" alt="Crested parakeet holding a photo">
</p>

<h1 align="center">Pixakeet</h1>

<p align="center">
  <b>Prepare, combine, rename and clean photos in bulk on Windows.</b><br>
  Everything happens on your PC: no account, no telemetry.
</p>

<p align="center">
  <a href="https://github.com/Kei333x/pixakeet/releases/latest"><img src="https://img.shields.io/github/v/release/Kei333x/pixakeet" alt="Latest release"></a>
  <a href="https://github.com/Kei333x/pixakeet/actions/workflows/ci.yml"><img src="https://github.com/Kei333x/pixakeet/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4" alt="Windows 10 and 11">
  <a href="LICENSE"><img src="https://img.shields.io/badge/code%20license-MIT-blue.svg" alt="Code license: MIT"></a>
</p>

<p align="center"><b>English</b> · <a href="README.it.md">Italiano</a></p>

<p align="center">
  <img src="docs/screenshots/prepare.png" width="840" alt="Prepare page: photo list, preview and conversion options">
</p>

| | |
|---|---|
| **Prepare** | Convert HEIC, JPG, PNG, WEBP, AVIF, TIFF, BMP and GIF; crop, resize and stay under a maximum file size |
| **Combine** | Collages, front and back pairs, PDFs with one photo per page |
| **Rename** | Names, dates and numbers in bulk, with preview and undo |
| **Privacy** | See and remove location and other hidden data |
| **Recognize** | Optional AI reads receipts, items for sale and cards, and suggests file names you check first |

Only *Recognize* sends photos online, to OpenRouter and with your own key. Originals are never overwritten without asking, and go to the Recycle Bin instead of being deleted. The interface is in English; Italian can be selected in *Settings*.

<p align="center">
  <img src="docs/screenshots/privacy.png" width="415" alt="Privacy page showing the location stored in a photo">
  <img src="docs/screenshots/check-names.png" width="415" alt="Check the names window with the names suggested for four receipts">
</p>

<p align="center"><sub>Demo pictures and data.</sub></p>

## Download

From the [latest release](https://github.com/Kei333x/pixakeet/releases/latest) take one of the two:

- **Installer**, `Pixakeet-<version>-windows-x64-setup.exe`: adds Pixakeet to the Start menu, for your user only and without administrator rights. It starts faster and updates by installing over it.
- **Portable**, `Pixakeet-<version>-windows-amd64.zip`: extract it and double-click `Pixakeet.exe`.

They need 64-bit Windows 10 or 11, not Python. They are not digitally signed, so SmartScreen may show a warning: compare the file's hash with `SHA256SUMS.txt` (`Get-FileHash <file>`), then *More info* → *Run anyway*.

Settings survive updates; uninstalling also leaves them, in `%APPDATA%\Pixakeet`. Up to version 1.1 the app was called **Photo Suite**: settings and key are picked up automatically.

**Contents:** [How to use it](#how-to-use-it) · [Tools](#tools) · [Settings](#settings) · [Development](#development) · [Troubleshooting](#troubleshooting) · [License](#license)

---

## How to use it

1. **Add files**: drop them (or whole folders) into the window, use *+ Add files* / *+ Folder*, or drop them straight onto the exe icon. Tick *Subfolders* to include what is inside subfolders too.
2. **Pick a tool** from the menu on the left.
3. **Set the options** in the panel on the right and press the button at the bottom.

Actions apply **to the selected files**; if none is selected, **to all** files in the list (the line below the list always says which).
When an operation ends, the status bar shows the result and **Open folder** opens the destination. While several files are being processed, **Stop** interrupts the work: finished files are kept, those in progress are completed.
The bird's crest follows the status bar: relaxed when ready, half raised while working, upright when it needs an answer from you, flat when something is wrong.

### Shortcuts

| Key | Action |
|---|---|
| `Ctrl+O` | Add files |
| `Ctrl+A` | Select all files |
| `Del` | Remove the selected files from the list (not from the disk) |
| `Ctrl+1` … `Ctrl+6` | Switch page |
| `Ctrl+Enter` | Main button of the page; in *Check the names*, confirm |
| `Alt+↑` `Alt+↓` or ▲ ▼ | Move the selected files (order matters for collages and PDFs) |
| Double-click | Open the file in the Windows viewer |

---

## Tools

### Prepare
- **Input formats:** HEIC/HEIF, JPG, PNG, WEBP, AVIF, TIFF, BMP, GIF, JFIF.
- **Output formats:** JPG, PNG, WEBP, AVIF or *Original* (same format, useful to resize or compress only).
- **Quality** from 40 to 100 (lossy formats).
- **Aspect ratio:** 1:1, 4:5, 3:4, 2:3, 9:16, A4, 5:4, 4:3, 3:2 and 16:9. *Crop* cuts from the center, *Add borders* keeps the whole photo and adds white borders (transparent if the photo has transparency).
- **Resize** by long side, width, height or percentage. Pixel values are a maximum and never enlarge; to enlarge, use a percentage above 100.
- **Maximum file size** in KB: quality is lowered until the file fits and, if that is not enough, resolution is lowered too. If the limit still cannot be met, the file is saved as small as possible and the app tells you. It applies to JPG, WEBP and AVIF: with PNG the field is off, and with *Original* the limit is ignored for the other formats.
- **Metadata:** keep EXIF, remove GPS only, or remove everything. Comments, XMP and photo editor data never reach the converted file.
- Text **watermark** with adjustable position and opacity.
- **Destination:** next to the originals, in the `converted` subfolder, or in a folder you choose; optional suffix (e.g. `_web`). Existing files are never overwritten, not even the original when the format stays the same (`_1`, `_2`, … is added).
- **Move originals to the Recycle Bin** after converting (asks for confirmation). If format, folder and name stay the same, the converted file takes the original's name. If the Recycle Bin cannot take the file (network drives, memory cards and USB sticks, Recycle Bin turned off, file too large), the original stays where it is and the app tells you.
- **GIF, WEBP, PNG, AVIF and TIFF with several frames or pages:** conversion uses the first one only. So as not to lose the others, the app refuses these files with *Original* and when originals go to the Recycle Bin. HEICs and JPGs that contain other images or a video (motion photos) are converted, but the original stays and the app tells you.
- **Recipes:** one click sets format, aspect ratio, dimensions, file size and metadata; watermark and destination stay as they were.

| Recipe | Settings |
|---|---|
| Open anywhere | JPG quality 95, dimensions and metadata unchanged (useful for HEIC) |
| For a website | WEBP 80, long side up to 1920 px, no metadata |
| To attach | JPG 75, long side up to 1280 px, max 500 KB, no GPS |
| To post | JPG 90, width up to 1080 px, no metadata |
| Listing | JPG 85, long side up to 1600 px, no metadata |

- **Your own recipes:** *+ Save these options* saves every option on the page under a name, watermark and destination included. Sending originals to the Recycle Bin is not saved: you choose it each time. The ✕ next to the name deletes the recipe.

Photo orientation (the EXIF rotation written by phones) is always applied correctly.

### Combine
- **One collage:** all files in a single image; you choose where to save it (JPG or PNG).
- **In pairs:** one collage for every 2 files, in list order (e.g. front + back), saved as `FirstFileName_collage.jpg` next to the first file. With an odd number of files the last one is left out and the app tells you.
- **PDF:** one photo per page, in list order, in a file you choose. A4 pages (portrait or landscape to match the photo) or the same size as the photo, margin from 0 to 40 mm and three file sizes. Photo metadata does not go into the PDF.
- **Collage layout:** grid (automatic or 1 to 6 columns), horizontal or vertical.
- **Photo fit:** *Fit* shows the whole image, *Fill* crops it to fill the cell.
- Adjustable **gap, margin** and **background color**.
- **Preview** before saving.
- With a very large number of photos the cells shrink: a collage never exceeds 150 megapixels or 65,000 px per side.

### Rename
Name pattern with placeholders (the buttons below the field insert the most common ones):

| Placeholder | Meaning |
|---|---|
| `{name}` | original name |
| `{n}` / `{n:03}` | sequence number (`{n:03}` → 001, 002, …) |
| `{date}` / `{time}` | EXIF capture date and time (if missing, the file's modification date) |
| `{folder}` | folder name |
| `{ext}` | original extension, without the dot |
| `{width}` / `{height}` | dimensions in pixels |

The Italian placeholders (`{nome}`, `{data}`, …) work too, whatever the language. You can also set a start number, find and replace, and letter case. The preview updates as you type (first 40 files).
If a file cannot be renamed, for example because it is open in another program, the whole batch goes back to its original names.
**↶ Undo** reverts the last rename (including those made by *Recognize*) as long as the app stays open.

### Privacy
- Shows the data of the selected file: camera, lens, date taken, exposure and **GPS location** (marked with ⚠, even when it is stored outside EXIF).
- **Remove all** metadata or **GPS only**.
- Saves a **`_clean` copy** or **overwrites** the original (asks for confirmation).
- Orientation, color profile and file dates are always kept, so the photo looks and sorts as before.
- *GPS only* removes coordinates everywhere, along with the whole XMP block. Place names typed into IPTC fields (caption, city) stay: use *Remove all* to delete them.

| Format | How it is cleaned |
|---|---|
| JPG, PNG, WEBP, GIF | **No recompression**: pixels stay identical, animations included |
| TIFF, BMP | Rewritten without loss, all pages. With *GPS only*, a TIFF with shooting data is saved uncompressed and can get larger |
| HEIC, AVIF | Re-encoded at quality 95 |

TIFF, HEIC and AVIF files with more than 8 bits per channel would drop to 8: for these *Overwrite* is refused and only the copy is available.

Content appended to JPG photos is removed too, because it can contain the location: the video of *motion photos* and secondary images (HDR gain map, depth). This also happens with *GPS only*.

### Recognize
The AI looks at the photos, reads their data and suggests a name. It needs an OpenRouter key (see *Settings*): photos are sent to OpenRouter reduced to 1600 px and without metadata.

| Card | Data read | Suggested name |
|---|---|---|
| PSA graded card | name, number, serial, grade, front or back | `Name_Number_XXX_front` / `_back` (XXX = last 3 digits of the serial) |
| Item for sale | item, brand, color, size | `{title}_{brand}_{color}_{size}` |
| Receipt or document | date, issuer, type, total | `{date}_{issuer}_{total}` |
| Your own card | up to 8 pieces of data you choose | all the data in a row |

The name pattern can be changed, except for PSA cards. Missing data disappears from the name along with its separator; `{original}` is the current name. A photo with no data at all keeps its name.

1. **Read:** analyzes 4 photos in parallel. If the service is busy it retries by itself, up to 3 attempts.
2. **Rename…:** opens *Check the names*, with the photo next to the data. You can correct any value, leave a file out or cancel: **no file is renamed until you confirm**. ⚠ marks data the AI could not read.
3. **Collage** (PSA cards only): front | back side by side, saved as `Name_Number_Serial.jpg` in the front's folder. It uses the data read, including your corrections: to check it first, go through *Rename…*.

Steps 2 and 3 read any photo not read yet. The data and your corrections stay on your PC: the same photo is not sent and paid for twice, even if its name or folder changes. To read it again, press *Read* when all the chosen photos have already been read.

For PSA cards, front and back are paired **by serial number**, in any order. A correction applies to both sides while *Correct the other side too* is ticked. If the batch contains only the back and the AI cannot tell its name, the name comes from a `…_XXX_front` file already in the same folder, as long as only one card has those 3 digits.

### Settings
- **Language:** English or Italian. The change is immediate and keeps files and options.
- **OpenRouter API key** and **model** (default `google/gemini-2.5-flash`), with a *Check key* button.
- **Forget saved readings:** deletes all data read by the AI from your PC.
- **Dark/light** theme (switch at the bottom left).

Settings (language, key, last options used, recipes, theme) are stored in `%APPDATA%\Pixakeet\settings.json`, **not** inside the exe. The key is **encrypted** with Windows data protection (DPAPI): it can only be read by your account on this PC. You can also provide it through the `OPENROUTER_API_KEY` environment variable.

Data read by the AI is in `%APPDATA%\Pixakeet\recognized.json`, encrypted like the key: it can contain amounts and names taken from receipts and documents.

If you come from Photo Suite, settings are read from `%APPDATA%\PhotoSuite` until you save new ones. That folder is not modified. **Version 1.0 stored the key there in plain text:** once you no longer use the old version, delete the folder.

---

## Development

### Structure

```
├── Pixakeet.py          entry point
├── build.bat            tests the code and creates the exe and the installer
├── Pixakeet.spec        PyInstaller configuration
├── requirements.txt     app dependencies
├── requirements-dev.txt dependencies for tests, lint and build
├── pyproject.toml       pytest and ruff configuration
├── CHANGELOG.md         version history (in Italian)
├── LICENSE              MIT license, for the code
├── THIRD-PARTY-NOTICES.txt  licenses of everything inside the exe and the installer
├── tools\               builds libheif without GPL parts and the installer, lists the licenses
├── BRAND.md             what the license does not cover: name and mascot
├── SECURITY.md          how to report a vulnerability
├── docs\screenshots\    pictures of this page
├── .github\workflows\   automated tests on GitHub
├── assets\              icon, bird and wordmark used by the app
│   └── brand\           sources of the drawings and render.py, which regenerates them with Chrome
├── pixakeet\
│   ├── core.py          conversion, crop, collage, PDF, rename, safe file writing
│   ├── metadata.py      metadata removal, format by format
│   ├── trash.py         move to the Recycle Bin, refused when not recoverable
│   ├── recipes.py       built-in recipes and validation of saved ones
│   ├── ai.py            sending photos to OpenRouter, PSA card rules
│   ├── recognize.py     Recognize cards, suggested names, saved readings
│   ├── i18n.py          interface languages and English texts
│   ├── settings.py      reading and writing settings.json
│   ├── dpapi.py         encryption of the API key
│   ├── theme.py         colors, font and images
│   ├── ui.py            interface (customtkinter + tkinterdnd2)
│   └── ui_recognize.py  Recognize page and Check the names window
└── tests\               automated tests (including on the real window, hidden)
```

Modules other than `ui*.py` and `theme.py` do not depend on the interface and can be used from scripts. Code comments are in Italian.

### Run from source
```
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python Pixakeet.py [files or folders to load]
```
Tested with Python 3.14, Pillow 13, pillow-heif 1.9 and customtkinter 6. Pillow must be at least 13.0: earlier versions have known vulnerabilities in image reading.

### Tests and lint
```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
```

### Build the exe and the installer
```
build.bat
```
Prepares `.venv`, runs the tests and, if they pass, produces `dist\Pixakeet.exe` (single file, about 25 MB). The first time it also compiles libheif, which needs Docker and PowerShell 7: the one in the pillow-heif package includes x265, which is GPL. At the end it checks that every component of the exe is in `THIRD-PARTY-NOTICES.txt`.

It then creates the installer, `dist\Pixakeet-<version>-windows-x64-setup.exe`, with [NSIS](https://nsis.sourceforge.io) 3.11 or later. If NSIS is in an unusual folder, put its path in the `NSIS` environment variable. The version is set in `pixakeet\__init__.py`.

---

## Troubleshooting

| Problem | Solution |
|---|---|
| *Enter your OpenRouter API key* or error 401 in Recognize | Enter or regenerate the key in Settings and press *Check key* |
| A file shows as “unreadable” | The file is damaged or is not a supported image (the content counts, not the extension) |
| *Original kept* | The conversion worked, but the original contains other images or a video, is open in another program, or its drive has no Recycle Bin |
| *Has several frames or pages* | It is an animated or multi-page image: choose another output format and leave *Move originals to the Recycle Bin* off |
| The API key is empty after changing PC or account | The key is encrypted for the Windows user who saved it: enter it again |
| The exe is slow to start | This is normal: a single-file exe extracts itself to a temporary folder every time. The installed version starts faster |
| Windows SmartScreen blocks the exe or the installer | *More info* → *Run anyway* (they are not digitally signed) |
| The installer says that Pixakeet is running | Close it and press *Retry*: the installer never closes it by force, so as not to interrupt a conversion |

The version history is in [CHANGELOG.md](CHANGELOG.md) (in Italian).

## License

[MIT](LICENSE): you can use, modify and redistribute the code freely. It is provided as is, without warranty. The name and the parakeet are not covered by the MIT license: see [BRAND.md](BRAND.md). The exe also contains other people's software, each part under its own license: see [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt) or *Settings* → *About* → *Licenses*. The source code of libheif and libde265 (LGPL) is attached to every release. The wordmark font is a renamed subset of Merriweather Sans, under the [OFL](assets/brand/OFL-MerriweatherSans.txt) license.
