"""Licenze di ciò che finisce dentro Pixakeet.exe.

  python tools/notices.py                 riscrive THIRD-PARTY-NOTICES.txt
  python tools/notices.py --check EXE     errore se l'exe contiene qualcosa di non elencato, o x265 (GPL),
                                          o se la cartella per l'installer ha file diversi dai suoi
"""
import importlib.metadata as metadata
import pathlib
import platform
import re
import ssl
import sys
import tkinter

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEXTS, HEIF = ROOT / "tools/licenses", ROOT / "vendor/libheif/licenses"
OUTPUT = ROOT / "THIRD-PARTY-NOTICES.txt"
SOURCES = (ROOT / "tools/libheif/sources.txt").read_text(encoding="utf-8")
PYTHON = pathlib.Path(sys.base_prefix)


def dist(name):
    """Testi di licenza e versione di un pacchetto installato."""
    found = metadata.distribution(name)
    files = [pathlib.Path(found.locate_file(f)) for f in found.files or [] if re.search(r"dist-info.*(LICEN|COPYING|NOTICE)", str(f), re.I)
             and "bundled" not in str(f)]
    if not files:
        raise SystemExit(f"nessuna licenza per {name}")
    return found.version, files


def native(name):
    return re.search(rf"{name}-([\d.]+)\.tar", SOURCES).group(1)


def components():
    """(nome, versione, licenza, indirizzo, testi, moduli Python, file binari)"""
    tcl = tkinter.Tcl().eval("info patchlevel")
    python = [PYTHON / "LICENSE.txt", TEXTS / "python-incorporated.txt"]
    yield ("Python, with its bundled libraries", platform.python_version(), "PSF-2.0 and others, see text", "https://www.python.org", python, (),
           r"python3\d+\.dll|_?\w+\.pyd|libffi-\d+\.dll|zlib1\.dll")
    yield ("OpenSSL", ssl.OPENSSL_VERSION.split()[1], "Apache-2.0", "https://www.openssl.org", [], (), r"lib(crypto|ssl)-3\.dll")
    yield ("Microsoft Visual C++ runtime", "14", "Microsoft Distributable Code, see the Python text", "https://learn.microsoft.com", [], (),
           r"VCRUNTIME140(_1)?\.dll")
    yield "Tcl", tcl, "TCL (BSD style)", "https://www.tcl-lang.org", [TEXTS / "tcl.txt"], (), r"tcl86t\.dll"
    yield "Tk", tcl, "TCL (BSD style)", "https://www.tcl-lang.org", [TEXTS / "tk.txt"], (), r"tk86t\.dll"
    yield ("PyInstaller bootloader", dist("pyinstaller")[0], "GPL-2.0-or-later with an exception that allows any license for the exe",
           "https://pyinstaller.org", dist("pyinstaller")[1], (), None)
    yield ("Pillow, with its bundled libraries", *_dist("pillow"), "https://python-pillow.github.io", dist("pillow")[1], ("PIL",),
           r"PIL\\_\w+\.cp\d+-win_amd64\.pyd")
    yield "Raqm (inside Pillow)", "0.11", "MIT", "https://github.com/HOST-Oman/libraqm", [TEXTS / "raqm.txt"], (), None
    yield "libaom (inside Pillow)", "3.14", "BSD-2-Clause, with patent license", "https://aomedia.googlesource.com/aom", [TEXTS / "aom.txt"], (), None
    yield "dav1d (inside Pillow)", "1.5", "BSD-2-Clause", "https://code.videolan.org/videolan/dav1d", [TEXTS / "dav1d.txt"], (), None
    yield "libyuv (inside Pillow)", "", "BSD-3-Clause", "https://chromium.googlesource.com/libyuv/libyuv", [TEXTS / "libyuv.txt"], (), None
    yield ("pillow-heif", *_dist("pillow_heif"), "https://github.com/bigcat88/pillow_heif", dist("pillow_heif")[1], ("pillow_heif",),
           r"_pillow_heif\.cp\d+-win_amd64\.pyd")
    yield ("libheif", native("libheif"), "LGPL-3.0-or-later", "https://github.com/strukturag/libheif", [HEIF / "libheif.txt"], (),
           r"libheif-\w+\.dll")
    yield ("libde265 (inside libheif)", native("libde265"), "LGPL-3.0-or-later", "https://github.com/strukturag/libde265",
           [HEIF / "libde265.txt"], (), None)
    yield ("Kvazaar (inside libheif)", native("kvazaar"), "BSD-3-Clause", "https://github.com/ultravideo/kvazaar", [HEIF / "kvazaar.txt"], (), None)
    yield ("GCC runtime (inside libheif)", "", "GPL-3.0-or-later with the GCC Runtime Library Exception, which allows any license",
           "https://gcc.gnu.org", [HEIF / "gcc.txt"], (), None)
    yield "MinGW-w64 runtime (inside libheif)", "", "MIT, BSD and public domain", "https://www.mingw-w64.org", [HEIF / "mingw-w64.txt"], (), None
    yield ("customtkinter", *_dist("customtkinter"), "https://github.com/TomSchimansky/CustomTkinter", dist("customtkinter")[1],
           ("customtkinter",), None)
    yield ("Roboto font (inside customtkinter)", "", "Apache-2.0, see the Requests text", "https://fonts.google.com/specimen/Roboto", [], (), None)
    yield "darkdetect", *_dist("darkdetect"), "https://github.com/albertosottile/darkdetect", dist("darkdetect")[1], ("darkdetect",), None
    yield "packaging", *_dist("packaging"), "https://github.com/pypa/packaging", dist("packaging")[1], ("packaging",), None
    yield "tkinterdnd2", *_dist("tkinterdnd2"), "https://github.com/Eliav2/tkinterdnd2", dist("tkinterdnd2")[1], ("tkinterdnd2",), None
    yield ("tkdnd (inside tkinterdnd2)", "2.10.3", "TCL (BSD style)", "https://github.com/petasis/tkdnd", [TEXTS / "tkdnd.txt"], (),
           r"tkinterdnd2\\tkdnd\\win-x64\\libtkdnd[\d.]+\.dll")
    yield "Requests", *_dist("requests"), "https://requests.readthedocs.io", dist("requests")[1], ("requests",), None
    yield "urllib3", *_dist("urllib3"), "https://urllib3.readthedocs.io", dist("urllib3")[1], ("urllib3",), None
    yield "idna", *_dist("idna"), "https://github.com/kjd/idna", dist("idna")[1], ("idna",), None
    yield ("charset-normalizer", *_dist("charset-normalizer"), "https://github.com/jawah/charset_normalizer", dist("charset-normalizer")[1],
           ("charset_normalizer",), r"charset_normalizer\\\w+\.cp\d+-win_amd64\.pyd")
    yield "certifi", *_dist("certifi"), "https://github.com/certifi/python-certifi", dist("certifi")[1], ("certifi",), None
    yield "NSIS, for the installer", "", "zlib, bzip2 and CPL-1.0, see text", "https://nsis.sourceforge.io", [TEXTS / "nsis.txt"], (), None
    yield ("Wordmark font, subset of Merriweather Sans", "", "OFL-1.1", "https://github.com/SorkinType/Merriweather-Sans",
           [ROOT / "assets/brand/OFL-MerriweatherSans.txt"], (), None)


def _dist(name):
    info = metadata.metadata(name)
    # customtkinter dichiara CC0 nei dati del pacchetto, ma il testo allegato è MIT: vale quello, il più esigente
    named = {"customtkinter": "MIT", "tkinterdnd2": "MIT"}.get(name) or info.get("License-Expression") or info.get("License")
    return info["Version"], named


INTRO = """Pixakeet - licenses

Pixakeet's own code is released under the MIT license, below. Its name and mascot are not: see BRAND.md.
Pixakeet.exe and its installer also contain the software listed here, each part under its own license.

libheif and libde265 are covered by the GNU LGPL version 3, included below together with the GNU GPL that it refers to.
They are used unmodified, as a separate DLL. Their complete source code and the scripts that build the DLL are in
libheif-{heif}-sources.zip, published next to the exe on https://github.com/Kei333x/pixakeet/releases
You may modify them and rebuild Pixakeet with your version: replace vendor\\libheif\\libheif.dll and run build.bat.
Nothing in Pixakeet's terms forbids modifying these libraries or reverse engineering to debug such changes.

Portions of this software are copyright The FreeType Project (https://freetype.org). All rights reserved.
This software is based in part on the work of the Independent JPEG Group.

"""


def text():
    rows = list(components())
    out = [INTRO.format(heif=native("libheif"))]
    out += [f"* {name}{' ' + version if version else ''}\n    {kind}\n    {url}\n" for name, version, kind, url, *_ in rows]
    for name, files in [("Pixakeet", [ROOT / "LICENSE"])] + [(row[0], row[4]) for row in rows]:
        for path in files:
            body = path.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\f", "\n").strip()
            out.append(f"\n\n{'=' * 100}\n{name} - {path.name}\n{'=' * 100}\n\n{body}\n")
    return "".join(out)


def check(exe):
    from PyInstaller.archive.readers import CArchiveReader

    rows = list(components())
    archive = CArchiveReader(exe)
    binaries = re.compile("|".join(f"(?:{row[6]})" for row in rows if row[6]))
    modules = {m for row in rows for m in row[5]} | set(sys.stdlib_module_names) | {"pixakeet"}
    problems = [f"binario non elencato: {n}" for n in archive.toc if re.search(r"\.(dll|pyd|exe)$", n, re.I) and not binaries.fullmatch(n)]
    bundled = {n.split(".")[0] for n in archive.open_embedded_archive("PYZ.pyz").toc}
    problems += [f"modulo non elencato: {n}" for n in sorted(bundled - modules) if not n.startswith("_sysconfigdata")]
    heif = [n for n in archive.toc if n.startswith("libheif-")]
    if len(heif) != 1 or archive.extract(heif[0]) != (HEIF.parent / "libheif.dll").read_bytes():
        problems.append("libheif non è quella compilata da tools/libheif")
    problems += [f"contiene x265 (GPL): {n}" for n in archive.toc if n.lower().endswith((".dll", ".pyd")) and b"x265_api_get" in archive.extract(n)]
    if archive.extract(OUTPUT.name) != OUTPUT.read_bytes() or OUTPUT.read_text(encoding="utf-8") != text():
        problems.append(f"{OUTPUT.name} non è aggiornato")
    folder = pathlib.Path(exe).with_suffix("") / "_internal"
    for path in folder.rglob("*"):
        name = str(path.relative_to(folder))
        if path.suffix.lower() in (".dll", ".pyd", ".exe") and (name not in archive.toc or archive.extract(name) != path.read_bytes()):
            problems.append(f"solo nella cartella per l'installer: {name}")
    return problems


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check"]:
        found = check(sys.argv[2])
        print("\n".join(found) or "OK: ogni componente dell'exe ha la sua licenza, niente x265")
        sys.exit(bool(found))
    OUTPUT.write_text(text(), encoding="utf-8", newline="\n")
    print(f"{OUTPUT.name}: {len(list(components()))} componenti")
