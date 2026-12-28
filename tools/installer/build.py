"""Crea dist\\Pixakeet-<versione>-windows-x64-setup.exe da dist\\Pixakeet. Serve NSIS 3.11 o successivo."""
import os
import pathlib
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from pixakeet import __version__  # noqa: E402

SOURCE = ROOT / "dist/Pixakeet"
PLACES = (os.environ.get("NSIS", ""), r"C:\Program Files (x86)\NSIS", os.path.expandvars(r"%LOCALAPPDATA%\tauri\NSIS"))


def side(path):
    """Striscia a sinistra delle pagine di benvenuto e fine: 164x314, disegnata al doppio per gli schermi ingranditi."""
    picture = Image.new("RGB", (328, 628), "#16324F")
    mascot = Image.open(ROOT / "assets/mascot-idle.png").convert("RGBA")
    mascot.thumbnail((290, 400))
    picture.paste(mascot, ((328 - mascot.width) // 2, 628 - mascot.height - 60), mascot)
    word = Image.open(ROOT / "assets/wordmark-dark.png").convert("RGBA")
    word.thumbnail((270, 120))
    picture.paste(word, ((328 - word.width) // 2, 70), word)
    picture.save(path, "BMP")


def main():
    makensis = next((p for p in (os.path.join(place, "makensis.exe") for place in PLACES if place) if os.path.isfile(p)), None)
    if not makensis:
        sys.exit("NSIS non trovato: installalo da https://nsis.sourceforge.io o indica la sua cartella nella variabile NSIS")
    if not (SOURCE / "Pixakeet.exe").is_file():
        sys.exit(r"Manca dist\Pixakeet: esegui prima PyInstaller con Pixakeet.spec")
    out = ROOT / f"dist/Pixakeet-{__version__}-windows-x64-setup.exe"
    size = sum(f.stat().st_size for f in SOURCE.rglob("*") if f.is_file()) // 1024
    with tempfile.TemporaryDirectory() as work:
        side(os.path.join(work, "side.bmp"))
        values = {"VERSION": __version__, "OUT": out, "SOURCE": SOURCE, "ICON": ROOT / "assets/icon.ico",
                  "SIDE": os.path.join(work, "side.bmp"), "SIZE_KB": size}
        subprocess.run([makensis, "/V2", "/WX", "/INPUTCHARSET", "UTF8", *(f"/D{k}={v}" for k, v in values.items()),  # noqa: S603
                        str(pathlib.Path(__file__).with_name("installer.nsi"))], check=True)
    print(f"Creato {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
