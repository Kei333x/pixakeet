"""Rigenera icona e disegni in assets/ da bird.js, con Chrome senza finestra."""
import base64
import os
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
CHROME = os.environ.get("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
POSES = {"idle": "{lift:.6}", "work": "{lift:1.7,nod:4,tool:10}", "ask": "{lift:3,nod:-6,tool:-4}",
         "error": "{lift:0,nod:9,tool:14,blink:.5}"}


def shoot(body, width, height, scale=1):
    with open(os.path.join(HERE, "bird.js"), encoding="utf-8") as f:
        script = f.read()
    with open(os.path.join(HERE, "title-800i.woff"), "rb") as f:
        font = base64.b64encode(f.read()).decode()
    page = (f"<!doctype html><meta charset=utf-8><style>@font-face{{font-family:T;src:url(data:font/woff;base64,{font})}}"
            f"body{{margin:0;overflow:hidden}}svg{{display:block}}</style><script>{script}</script>{body}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        html, png = os.path.join(tmp, "p.html"), os.path.join(tmp, "p.png")
        with open(html, "w", encoding="utf-8") as f:
            f.write(page)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",  # noqa: S603
                        f"--user-data-dir={tmp}\\profile",
                        f"--force-device-scale-factor={scale}", "--default-background-color=00000000",
                        "--virtual-time-budget=2000", f"--window-size={max(width, 500)},{max(height, 400)}",
                        f"--screenshot={png}", "file:///" + html.replace("\\", "/")], check=True, capture_output=True, timeout=60)
        with Image.open(png) as img:
            return img.convert("RGBA").crop((0, 0, width * scale, height * scale))


def bird(pose, box, width, height, style="", bust="false"):
    return (f'<svg id="b" viewBox="{box}" width="{width}" height="{height}" style="{style}"></svg>'
            f'<script>Bird.live(document.getElementById("b"),{pose},{bust})</script>')


def main():
    for name, pose in POSES.items():
        shoot(bird(pose, "-170 -230 400 400", 120, 120, "background:#FF7A59;border-radius:26px", "true"),
              120, 120, 2).save(os.path.join(OUT, f"mascot-{name}.png"), optimize=True)
    full = shoot(bird(POSES["idle"], "-330 -200 640 880", 400, 550), 400, 550, 1)
    full.crop(full.getbbox()).save(os.path.join(OUT, "bird.png"), optimize=True)
    for name, color in (("light", "#16324F"), ("dark", "#FFF3C4")):
        word = shoot(f'<div style="font:italic 800 60px T;letter-spacing:-.03em;padding:20px;color:{color}">Pixakeet</div>', 420, 120, 2)
        word.crop(word.getbbox()).save(os.path.join(OUT, f"wordmark-{name}.png"), optimize=True)
    sizes = (16, 20, 24, 32, 40, 48, 64, 128, 256)
    with open(os.path.join(HERE, "icon.svg"), encoding="utf-8") as f:
        svg = f.read()
    icons = [shoot(svg.replace("<svg ", f'<svg width="{s}" height="{s}" ', 1), s, s) for s in sizes]
    icons[-1].save(os.path.join(OUT, "icon.png"), optimize=True)
    icons[-1].save(os.path.join(OUT, "icon.ico"), sizes=[(s, s) for s in sizes], append_images=icons[:-1])


if __name__ == "__main__":
    sys.exit(main())
