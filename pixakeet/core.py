"""Operazioni sulle immagini: conversione, ridimensionamento, collage, rinomina, metadati."""
import ctypes
import io
import math
import os
import re
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass
from datetime import datetime
from typing import NamedTuple

from PIL import ExifTags, Image, ImageCms, ImageColor, ImageDraw, ImageFont, ImageOps
from pillow_heif import register_heif_opener

from . import i18n, metadata, trash
from .i18n import tr
from .metadata import GPS_IFD, ORIENTATION

register_heif_opener()
Image.MAX_IMAGE_PIXELS = 300_000_000
MAX_OUTPUT_PIXELS = 300_000_000
MAX_COLLAGE_PIXELS = 150_000_000
MAX_JPEG_SIDE = 65_000
MAX_JPEG_EXIF = 65_533
MAX_PDF_SIDE = 14_400  # punti: oltre, Acrobat non apre la pagina

INPUT_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif",
             ".heic", ".heif", ".avif", ".jfif"}

# Solo i decoder che servono: il contenuto decide il formato, non l'estensione, e senza questo
# elenco un file PostScript rinominato .jpg verrebbe passato a Ghostscript. JPEG comprende MPO.
DECODERS = ("JPEG", "PNG", "WEBP", "BMP", "DIB", "TIFF", "GIF", "HEIF", "AVIF")

OUTPUT_FORMATS = {  # etichetta -> (formato PIL, estensione)
    "JPG": ("JPEG", ".jpg"),
    "PNG": ("PNG", ".png"),
    "WEBP": ("WEBP", ".webp"),
    "AVIF": ("AVIF", ".avif"),
    "Originale": (None, None),
}
CROPS = {  # etichetta -> larghezza / altezza
    "Originale": None, "1:1": 1, "4:5": 4 / 5, "3:4": 3 / 4, "2:3": 2 / 3, "9:16": 9 / 16, "A4": 210 / 297,
    "5:4": 5 / 4, "4:3": 4 / 3, "3:2": 3 / 2, "16:9": 16 / 9,
}
CROP_MODES = ("Ritaglia", "Aggiungi bordi")
PDF_PAGES = ("A4", "Come la foto")
PDF_WEIGHTS = {"Leggero": (1400, 72), "Medio": (2300, 82), "Massimo": (6000, 92)}  # etichetta -> (lato lungo, qualità)
RESIZE_MODES = ("Nessuno", "Lato lungo", "Larghezza", "Altezza", "Percentuale")
METADATA_MODES = ("Mantieni", "Rimuovi GPS", "Rimuovi tutti")
WATERMARK_POSITIONS = ("Basso destra", "Basso sinistra", "Alto destra", "Alto sinistra", "Centro")
LAYOUTS = ("Griglia", "Orizzontale", "Verticale")
FITS = ("Adatta", "Riempi")
CASES = ("Invariato", "minuscolo", "MAIUSCOLO", "Iniziali Maiuscole")

ILLEGAL_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL", *(f"{d}{i}" for d in ("COM", "LPT") for i in range(1, 10))}


def is_image(path):
    return os.path.splitext(path)[1].lower() in INPUT_EXT


def scan_folder(folder, recursive=False):
    found = []
    if recursive:
        for root, _, files in os.walk(folder):
            found += [os.path.join(root, f) for f in files if is_image(f)]
    else:
        found = [os.path.join(folder, f) for f in os.listdir(folder)
                 if is_image(f) and os.path.isfile(os.path.join(folder, f))]
    return sorted(found, key=lambda p: p.lower())


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


# Su Windows un file aperto in lettura non si può rinominare né eliminare: letture brevi e rinomine
# si alternano su questo blocco, altrimenti le miniature in caricamento farebbero fallire le rinomine.
FILE_LOCK = threading.RLock()


def open_raw(path):
    """Oltre MAX_IMAGE_PIXELS Pillow si limita ad avvisare: qui ci si ferma prima di decodificare."""
    img = Image.open(path, formats=DECODERS)
    if img.width * img.height > Image.MAX_IMAGE_PIXELS:
        size = img.size
        img.close()
        raise ValueError(tr("immagine troppo grande: {w} × {h} px", w=size[0], h=size[1]))
    return img


def open_image(path, max_size=None):
    """Apre l'immagine applicando l'orientamento EXIF. Con max_size=(l, a) il risultato sta in quel
    riquadro e i JPEG vengono decodificati direttamente a risoluzione ridotta."""
    with FILE_LOCK, open(path, "rb") as f:
        data = io.BytesIO(f.read())
    with open_raw(data) as img:
        if max_size:
            side = max(max_size)
            img.draft(img.mode, (side, side))
        img.load()
        out = ImageOps.exif_transpose(img)
    if max_size:
        if out.mode in ("P", "PA", "1", "I", "F") or out.mode.startswith("I;16"):  # non si riducono con un filtro
            out = _normalize(out, None, to_8bit=True, edits=True)[0]
        out.thumbnail(max_size, Image.LANCZOS)
    return out


def oriented_size(path):
    """Dimensioni dopo la rotazione EXIF, senza decodificare i pixel."""
    with FILE_LOCK, open_raw(path) as img:
        w, h = img.size
        already_applied = img.format in ("TIFF", "HEIF")
        if not already_applied and img.getexif().get(ORIENTATION) in (5, 6, 7, 8):
            return h, w
        return w, h


def image_info(path):
    with FILE_LOCK, open_raw(path) as img:
        return {"format": (img.format or os.path.splitext(path)[1][1:]).upper(),
                "size": img.size, "bytes": os.path.getsize(path)}


def _numbered(path):
    yield path
    base, ext = os.path.splitext(path)
    i = 1
    while True:
        yield f"{base}_{i}{ext}"
        i += 1


def unique_path(path):
    return next(p for p in _numbered(path) if not os.path.exists(p))


def write_new(path, data, durable=False):
    """Scrive senza mai sovrascrivere: il nome viene riservato in modo atomico, quindi due
    conversioni in parallelo non possono scegliere lo stesso file. durable: attende che i dati siano
    sul disco (serve prima di eliminare l'originale). Restituisce il percorso usato."""
    for candidate in _numbered(path):
        try:
            f = open(candidate, "xb")
        except FileExistsError:
            continue
        try:
            with f:
                f.write(data)
                if durable:
                    f.flush()
                    os.fsync(f.fileno())
        except BaseException:
            os.remove(candidate)
            raise
        return candidate


def read_text(path, attempts=4):
    """Un antivirus o un backup possono tenere occupato il file per un istante."""
    for left in range(attempts - 1, -1, -1):
        try:
            with open(path, encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            raise
        except OSError:
            if not left:
                raise
            time.sleep(0.1)


def set_aside(path):
    """Conserva come .bak un file dell'app che non si riesce a leggere, prima di scriverne uno nuovo."""
    if os.path.exists(path):
        os.replace(path, path + ".bak")


def replace_file(path, data):
    """Sostituisce il contenuto in modo atomico: se qualcosa va storto resta il file precedente."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)), prefix=".pixakeet_", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        with FILE_LOCK:
            os.replace(tmp, path)
    except BaseException:
        os.remove(tmp)
        raise
    return path


# ---------------------------------------------------------------- metadati

def read_metadata(path):
    """Restituisce una lista di (etichetta, valore) leggibili."""
    rows = []
    hidden_gps = _has_embedded_gps(path)
    with FILE_LOCK, open_raw(path) as img:
        rows.append((tr("Nome"), os.path.basename(path)))
        rows.append((tr("Formato"), img.format or "?"))
        rows.append((tr("Dimensioni"), f"{img.width} × {img.height} px"))
        rows.append((tr("Peso"), human_size(os.path.getsize(path))))
        rows.append((tr("Modalità colore"), img.mode))
        exif = img.getexif()
        if not exif:
            rows.append(("EXIF", tr("nessun metadato")))
            if hidden_gps:
                rows.append(("GPS", tr("⚠ posizione presente fuori dall'EXIF")))
            return rows
        wanted = {"Make": "Marca", "Model": "Modello", "LensModel": "Obiettivo",
                  "DateTimeOriginal": "Data scatto", "DateTime": "Data modifica",
                  "ExposureTime": "Esposizione", "FNumber": "Diaframma",
                  "ISOSpeedRatings": "ISO", "FocalLength": "Focale", "Software": "Software"}
        merged = dict(exif)
        try:
            merged.update(exif.get_ifd(ExifTags.IFD.Exif))
        except Exception:
            pass
        for tag_id, value in merged.items():
            name = ExifTags.TAGS.get(tag_id)
            if name in wanted:
                rows.append((tr(wanted[name]), _format_exif(name, value)))
        gps = exif.get_ifd(GPS_IFD)
        coords = _gps_to_decimal(gps) if gps else None
        if coords:
            rows.append(("GPS", tr("{lat:.6f}, {lon:.6f}  ⚠ posizione presente", lat=coords[0], lon=coords[1])))
        elif gps:
            rows.append(("GPS", tr("⚠ dati GPS presenti")))
        elif hidden_gps:
            rows.append(("GPS", tr("⚠ posizione presente fuori dall'EXIF")))
        else:
            rows.append(("GPS", tr("assente")))
    return rows


def _has_embedded_gps(path, block=4 * 1024 * 1024):
    """Legge a blocchi e libera FILE_LOCK tra l'uno e l'altro: un file enorme non ferma rinomine e miniature."""
    overlap = 64
    for start in range(0, os.path.getsize(path), block):
        with FILE_LOCK, open(path, "rb") as f:
            f.seek(start)
            if metadata.has_embedded_gps(f.read(block + overlap)):
                return True
    return False


def _format_exif(name, value):
    try:
        number = float(value)
        if name == "ExposureTime" and number > 0:
            return f"1/{round(1 / number)} s" if number < 1 else f"{number:g} s"
        if name == "FNumber":
            return f"f/{number:.1f}"
        if name == "FocalLength":
            return f"{number:.0f} mm"
    except (TypeError, ValueError, ArithmeticError):
        pass  # testo, oppure frazioni 0/0 scritte da alcune fotocamere
    return str(value).strip("\x00 ")


def _gps_to_decimal(gps):
    try:
        def conv(v):
            d, m, s = (float(x) for x in v)
            return d + m / 60 + s / 3600
        lat, lon = conv(gps[2]), conv(gps[4])
        if gps.get(1) == "S":
            lat = -lat
        if gps.get(3) == "W":
            lon = -lon
        return lat, lon
    except Exception:
        return None


def exif_date(path):
    try:
        with FILE_LOCK, open_raw(path) as img:
            exif = img.getexif()
            raw = exif.get_ifd(ExifTags.IFD.Exif).get(36867) or exif.get(306)
            if raw:
                return datetime.strptime(str(raw).strip("\x00 "), "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    return datetime.fromtimestamp(os.path.getmtime(path))


def strip_metadata(path, mode="all", out_path=None):
    """mode='all' rimuove tutto tranne orientamento e profilo colore, mode='gps' solo la posizione.
    JPEG, PNG, WEBP e GIF non vengono ricompressi. Senza out_path sostituisce l'originale;
    altrimenti crea un file nuovo. La data del file non cambia. Restituisce il percorso scritto."""
    times = os.stat(path)
    with open(path, "rb") as f:
        data = f.read()
    with open_raw(io.BytesIO(data)) as img:
        fmt = img.format
        clean = metadata.strip_container(data, fmt, img.getexif(), mode)
        if clean is None:
            if not out_path and metadata.bits_per_channel(img, data) > 8:
                raise ValueError(tr("ha più di 8 bit per canale e perderebbe qualità: usa «Copia _clean»"))
            clean = metadata.reencode_clean(img, mode, lambda frames, params: _save_frames(frames, fmt, params))
    written = write_new(out_path, clean) if out_path else replace_file(path, clean)
    os.utime(written, ns=(times.st_atime_ns, times.st_mtime_ns))
    _set_creation_time(written, times)
    return written


def _set_creation_time(path, times):
    """Solo su Windows, dove Esplora file può ordinare per data di creazione. Se non riesce non è un errore."""
    created = getattr(times, "st_birthtime_ns", None)
    if sys.platform != "win32" or not created:
        return
    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                     wintypes.DWORD, wintypes.HANDLE)
    kernel32.SetFileTime.argtypes = (wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel32.CreateFileW(path, 0x100, 7, None, 3, 0, None)  # FILE_WRITE_ATTRIBUTES, condiviso, solo se esiste
    if handle != wintypes.HANDLE(-1).value:
        kernel32.SetFileTime(handle, ctypes.byref(ctypes.c_uint64(created // 100 + 116_444_736_000_000_000)), None, None)
        kernel32.CloseHandle(handle)


def _save_frames(frames, fmt, params):
    buf = io.BytesIO()
    if fmt in ("HEIF", "AVIF"):
        params["quality"] = 95
        frames = [_normalize(f, None, to_8bit=True, edits=False)[0] if f.mode.startswith("I;16") else f for f in frames]
    if len(frames) > 1:
        params.update(save_all=True, append_images=frames[1:])
    if fmt in ("BMP", "DIB"):
        params = {}
    frames[0].save(buf, fmt, **params)
    return buf.getvalue()


# ---------------------------------------------------------------- conversione

@dataclass
class ConvertOptions:
    out_format: str = "JPG"
    quality: int = 90
    crop: str = "Originale"       # una chiave di CROPS
    crop_mode: str = "Ritaglia"   # Ritaglia | Aggiungi bordi
    resize_mode: str = "Nessuno"  # Nessuno | Lato lungo | Percentuale | Larghezza | Altezza
    resize_value: int = 1920
    max_kb: int = 0
    metadata: str = "Mantieni"    # Mantieni | Rimuovi GPS | Rimuovi tutti
    watermark: str = ""
    watermark_pos: str = "Basso destra"
    watermark_opacity: int = 60
    output: str = "Stessa cartella"  # Stessa cartella | Sottocartella | percorso assoluto
    subfolder: str = ""  # vuota: «convertite», nella lingua dell'interfaccia
    suffix: str = ""
    delete_original: bool = False


class ConvertResult(NamedTuple):
    path: str
    before: int
    after: int
    note: str = ""  # perché l'originale è rimasto, quando si chiedeva di toglierlo
    warning: str = ""  # la conversione è riuscita, ma non proprio come richiesto


def _crop(img, ratio, mode):
    """Porta l'immagine alla proporzione richiesta, tagliando al centro o aggiungendo bordi
    (trasparenti se l'immagine lo è, altrimenti bianchi)."""
    w, h = img.size
    wider = w / h > ratio
    if mode == "Ritaglia":
        cw, ch = (max(1, round(h * ratio)), h) if wider else (w, max(1, round(w / ratio)))
        left, top = (w - cw) // 2, (h - ch) // 2
        return img if (cw, ch) == (w, h) else img.crop((left, top, left + cw, top + ch))
    size = (w, max(h, round(w / ratio))) if wider else (max(w, round(h * ratio)), h)
    if size == (w, h):
        return img
    _check_pixels(size)
    if img.has_transparency_data and img.mode not in ("RGBA", "LA"):
        img = img.convert("RGBA")
    white = {"RGB": (255, 255, 255), "RGBA": (255, 255, 255, 0), "LA": (255, 0), "L": 255}.get(img.mode, 65535)
    canvas = Image.new(img.mode, size, white)
    canvas.paste(img, ((size[0] - w) // 2, (size[1] - h) // 2))
    canvas.info = dict(img.info)
    return canvas


def _check_pixels(size):
    if size[0] * size[1] > MAX_OUTPUT_PIXELS:
        raise ValueError(tr("Dimensioni richieste troppo grandi: {w} × {h} px", w=size[0], h=size[1]))


def _resize(img, mode, value):
    """Solo «Percentuale» può ingrandire: le misure in pixel sono un massimo."""
    w, h = img.size
    if mode == "Lato lungo" and max(w, h) > value:
        scale = value / max(w, h)
    elif mode == "Percentuale":
        scale = value / 100
    elif mode == "Larghezza" and w > value:
        scale = value / w
    elif mode == "Altezza" and h > value:
        scale = value / h
    else:
        return img
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    _check_pixels(size)
    return img.resize(size, Image.LANCZOS)


def _expand_palette(img):
    """Le modalità a tavolozza e a 1 bit non si possono ridimensionare con un filtro."""
    if img.mode == "1":
        return img.convert("L")
    return img.convert("RGBA" if img.has_transparency_data else "RGB")


def _normalize(img, icc, to_8bit, edits, fmt=None):
    """Porta l'immagine a una modalità che i formati di uscita sanno scrivere. Restituisce (img, icc)."""
    if img.mode in ("CMYK", "YCbCr", "LAB", "HSV"):
        if img.mode == "CMYK" and icc:
            try:
                srgb = ImageCms.createProfile("sRGB")
                return ImageCms.profileToProfile(img, io.BytesIO(icc), srgb, outputMode="RGB"), None
            except ImageCms.PyCMSError:
                pass
        return img.convert("RGB"), None  # il profilo descriveva lo spazio colore di partenza
    if img.mode.startswith("I;16") and to_8bit:
        return img.convert("I").point(lambda v: v * (1 / 257)).convert("L"), icc
    if img.mode in ("I", "F") and (to_8bit or fmt == "PNG"):
        low, high = img.getextrema()
        scale = 1 / 257 if high > 255 else 255 if img.mode == "F" and high <= 1 else 1
        return img.point(lambda v: v * scale).convert("L"), icc
    if img.mode in ("L", "RGB") and "transparency" in img.info and (edits or fmt != "PNG"):
        return img.convert(img.mode + "A"), icc  # un colore indicato come trasparente: solo il PNG sa scriverlo così
    if img.mode == "PA" or (img.mode in ("P", "1") and (edits or to_8bit)):
        return _expand_palette(img), icc
    return img, icc


def _watermark(img, text, pos, opacity):
    base = img.convert("RGBA")
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    size = max(14, base.width // 30)
    try:
        font = ImageFont.truetype("segoeuib.ttf", size)
    except OSError:
        font = ImageFont.load_default(size)
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    tw, th = right - left, bottom - top
    m = size
    xy = {"Basso destra": (base.width - tw - m, base.height - th - m),
          "Basso sinistra": (m, base.height - th - m),
          "Alto destra": (base.width - tw - m, m),
          "Alto sinistra": (m, m),
          "Centro": ((base.width - tw) // 2, (base.height - th) // 2)}[pos]
    alpha = round(255 * opacity / 100)
    draw.text((xy[0] + 2, xy[1] + 2), text, font=font, fill=(0, 0, 0, alpha // 2))
    draw.text(xy, text, font=font, fill=(255, 255, 255, alpha))
    out = Image.alpha_composite(base, layer)
    if img.has_transparency_data:
        return out
    return out.convert("L" if img.mode == "L" else "RGB")


def _encode(img, fmt, quality, exif, icc):
    buf = io.BytesIO()
    params = {}
    if exif:
        params["exif"] = exif
    if icc:
        params["icc_profile"] = icc
    if fmt == "JPEG":
        if img.mode not in ("RGB", "L"):
            img = flatten(img)
        _save_jpeg(buf, img, quality=quality, progressive=True, subsampling="4:2:0" if quality < 90 else "4:4:4", **params)
    elif fmt == "PNG":
        img.save(buf, "PNG", optimize=True, **params)
    elif fmt in ("WEBP", "AVIF"):
        img.save(buf, fmt, quality=quality, **({"method": 4} if fmt == "WEBP" else {}), **params)
    else:
        if fmt == "BMP" and img.mode not in ("RGB", "L", "P", "1"):
            img = flatten(img)
        img.save(buf, fmt, **({"quality": quality} if fmt in ("HEIF",) else {}), **params)
    return buf.getvalue()


def _save_jpeg(buf, img, **params):
    """Con optimize Pillow riserva uno spazio fisso, che una foto molto rumorosa può superare."""
    try:
        img.save(buf, "JPEG", optimize=True, **params)
    except OSError:
        buf.seek(0)
        buf.truncate()
        img.save(buf, "JPEG", **params | {"progressive": False})


def flatten(img, bg=(255, 255, 255)):
    if img.has_transparency_data:
        img = img.convert("RGBA")
        canvas = Image.new("RGB", img.size, bg)
        canvas.paste(img, mask=img.getchannel("A"))
        return canvas
    return img.convert("RGB")


def _fit_weight(img, fmt, data, quality, limit, exif, icc):
    """Riduce la qualità, e se non basta i pixel, finché il file sta in limit byte."""
    best, lo, hi = None, 20, quality - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        attempt = _encode(img, fmt, mid, exif, icc)
        if len(attempt) <= limit:
            best, lo = attempt, mid + 1
        else:
            data, hi = attempt, mid - 1
    while best is None and min(img.size) > 200:
        img = img.resize((round(img.width * .85), round(img.height * .85)), Image.LANCZOS)
        data = _encode(img, fmt, min(quality, 70), exif, icc)
        if len(data) <= limit:
            best = data
    return best or data


def output_dir_for(src, opts):
    if opts.output == "Stessa cartella":
        return os.path.dirname(os.path.abspath(src))
    if opts.output == "Sottocartella":
        return os.path.join(os.path.dirname(os.path.abspath(src)), opts.subfolder or tr("convertite"))
    return opts.output


def _copy_exif(source, gps):
    """Copia staccata dal file, senza orientamento (già applicato ai pixel), struttura del file di partenza
    e aggiunte dei programmi di fotoritocco. None se non resta nulla."""
    copy = Image.Exif()
    linked = (ExifTags.IFD.Exif, GPS_IFD)
    for tag, value in metadata.drop_structural(source).items():
        if tag not in (ORIENTATION, *linked, *metadata.EDITOR_TAGS):
            copy[tag] = value
    shooting = dict(source.get_ifd(ExifTags.IFD.Exif))
    for tag in (ExifTags.Base.ExifImageWidth, ExifTags.Base.ExifImageHeight):  # misure di prima di ruotare e ridurre
        shooting.pop(tag, None)
    if ExifTags.IFD.Interop in shooting:
        shooting[ExifTags.IFD.Interop] = source.get_ifd(ExifTags.IFD.Interop)
    position = source.get_ifd(GPS_IFD) if gps else {}
    copy.get_ifd(ExifTags.IFD.Exif).update(shooting)
    if position:
        copy.get_ifd(GPS_IFD).update(position)
    return copy if len(copy) or shooting or position else None


def convert_image(src, opts):
    """Converte/ottimizza un file. Restituisce un ConvertResult.
    Con opts.delete_original l'originale va nel Cestino; se non può andarci resta dov'è, con una nota."""
    before = os.path.getsize(src)
    fmt, ext = OUTPUT_FORMATS[opts.out_format]
    with open_raw(src) as raw:
        src_format = raw.format
        animated = src_format in ("GIF", "WEBP", "PNG", "TIFF", "AVIF") and getattr(raw, "n_frames", 1) > 1
        if animated and (fmt is None or opts.delete_original):
            raise ValueError(tr("ha più fotogrammi o pagine: ne resterebbe solo il primo"))
        extra_images = src_format in ("HEIF", "MPO") and getattr(raw, "n_frames", 1) > 1
        # prima di load, che per i TIFF chiude il file e perde i tag
        exif = None if opts.metadata == "Rimuovi tutti" else _copy_exif(raw.getexif(), gps=opts.metadata == "Mantieni")
        raw.load()
        icc = raw.info.get("icc_profile")
        img = ImageOps.exif_transpose(raw)

    if fmt is None:
        fmt = {"MPO": "JPEG", "DIB": "BMP"}.get(src_format, src_format)
        ext = os.path.splitext(src)[1].lower()

    if opts.delete_original and src_format == "JPEG":
        with FILE_LOCK, open(src, "rb") as f:
            extra_images = metadata.has_attached_media(f.read())

    exif_bytes = None
    if exif:
        exif_bytes = exif.tobytes()
        if fmt == "JPEG" and len(exif_bytes) > MAX_JPEG_EXIF:
            exif.get_ifd(ExifTags.IFD.Exif).pop(ExifTags.Base.MakerNote, None)
            exif_bytes = exif.tobytes()
            if len(exif_bytes) > MAX_JPEG_EXIF:
                raise ValueError(tr("EXIF troppo grande per un JPG: scegli «Rimuovi tutti»"))

    watermark = opts.watermark.strip()
    ratio = CROPS[opts.crop]
    edits = opts.resize_mode != "Nessuno" or bool(watermark) or bool(ratio)
    img, icc = _normalize(img, icc, to_8bit=fmt not in ("PNG", "TIFF") or bool(watermark), edits=edits, fmt=fmt)
    # Alcuni encoder copiano da info commenti, XMP ed EXIF: si tiene solo ciò che serve ai pixel.
    # Il profilo colore ICC, passato a parte, si mantiene sempre: non contiene dati personali.
    img.info = {k: v for k, v in img.info.items() if k == "transparency"}

    if ratio:
        img = _crop(img, ratio, opts.crop_mode)
    img = _resize(img, opts.resize_mode, opts.resize_value)
    if watermark:
        img = _watermark(img, watermark, opts.watermark_pos, opts.watermark_opacity)

    data = _encode(img, fmt, opts.quality, exif_bytes, icc)
    limit = opts.max_kb * 1024
    if limit and len(data) > limit and fmt in ("JPEG", "WEBP", "AVIF"):
        data = _fit_weight(img, fmt, data, opts.quality, limit, exif_bytes, icc)

    out_dir = output_dir_for(src, opts)
    os.makedirs(out_dir, exist_ok=True)
    name = os.path.splitext(os.path.basename(src))[0] + ILLEGAL_CHARS.sub("_", opts.suffix)
    out_path = os.path.join(out_dir, name + ext)
    written = write_new(out_path, data, durable=opts.delete_original)
    result = ConvertResult(written, before, len(data))
    if limit and len(data) > limit and fmt in ("JPEG", "WEBP", "AVIF"):
        result = result._replace(warning=tr("non si riesce a scendere sotto il peso richiesto: {size}", size=human_size(len(data))))
    if not opts.delete_original:
        return result
    if extra_images:
        return result._replace(note=tr("originale conservato: contiene altre immagini o un video"))
    try:
        with FILE_LOCK:
            trash.send(src)
    except OSError as e:
        return result._replace(note=tr("originale conservato: {e}", e=e.strerror or e))
    if os.path.normcase(os.path.abspath(out_path)) == os.path.normcase(os.path.abspath(src)):
        try:
            with FILE_LOCK:
                os.rename(written, src)
            return result._replace(path=src)
        except OSError:
            pass  # il nuovo file resta con il nome numerato, l'originale è nel Cestino
    return result


# ---------------------------------------------------------------- collage

def _fit(img, w, h, mode):
    if mode == "Riempi":
        return ImageOps.fit(img, (w, h), Image.LANCZOS)
    return ImageOps.contain(img, (w, h), Image.LANCZOS)


def _flat_srgb(img, bg=(255, 255, 255)):
    """RGB senza trasparenza e senza profilo colore: chi riceve i pixel non saprebbe quale profilo avevano."""
    img, icc = _normalize(img, img.info.get("icc_profile"), to_8bit=True, edits=True)
    img = flatten(img, bg)
    if icc:
        try:
            img = ImageCms.profileToProfile(img, io.BytesIO(icc), ImageCms.createProfile("sRGB"), outputMode="RGB")
        except (ImageCms.PyCMSError, OSError):
            pass  # profilo rovinato, o di un'immagine in scala di grigi
    return img


def _collage_geometry(sizes, layout, columns, spacing, margin, max_cell):
    n = len(sizes)
    if layout == "Orizzontale":
        rows, cols = 1, n
    elif layout == "Verticale":
        rows, cols = n, 1
    else:
        cols = min(columns, n) if columns else math.ceil(math.sqrt(n))
        rows = math.ceil(n / cols)

    aspect = sorted(w / h for w, h in sizes)[n // 2]  # aspetto mediano
    if layout == "Orizzontale":
        cell_h = min(max_cell, min(h for _, h in sizes))
        cell_w = cell_h * aspect
    else:
        cell_w = min(max_cell, min(w for w, _ in sizes))
        cell_h = cell_w / aspect

    gap_w = margin * 2 + (cols - 1) * spacing
    gap_h = margin * 2 + (rows - 1) * spacing
    scale = min(1, (MAX_JPEG_SIDE - gap_w) / (cols * cell_w), (MAX_JPEG_SIDE - gap_h) / (rows * cell_h),
                math.sqrt(MAX_COLLAGE_PIXELS / (cols * cell_w * rows * cell_h)))
    if scale <= 0:
        raise ValueError(tr("Troppe immagini per un solo collage"))
    cell_w, cell_h = max(1, int(cell_w * scale)), max(1, int(cell_h * scale))  # per difetto: mai oltre il lato massimo
    if max(gap_w + cols * cell_w, gap_h + rows * cell_h) > MAX_JPEG_SIDE:
        raise ValueError(tr("Troppe immagini per un solo collage"))
    return cols, rows, cell_w, cell_h


def build_collage(paths, layout="Griglia", columns=0, spacing=20, margin=20,
                  bg="#ffffff", fit="Adatta", max_cell=1600):
    """Layout: Orizzontale | Verticale | Griglia. Le immagini vengono uniformate e caricate
    una alla volta: la memoria usata dipende dal collage, non dal numero di foto."""
    cols, rows, cell_w, cell_h = _collage_geometry([oriented_size(p) for p in paths], layout, columns,
                                                   spacing, margin, max_cell)
    color = ImageColor.getrgb(bg)[:3]
    canvas = Image.new("RGB", (margin * 2 + cols * cell_w + (cols - 1) * spacing,
                               margin * 2 + rows * cell_h + (rows - 1) * spacing), color)
    for idx, path in enumerate(paths):
        r, c = divmod(idx, cols)
        tile = _fit(_flat_srgb(open_image(path), color), cell_w, cell_h, fit)
        x = margin + c * (cell_w + spacing) + (cell_w - tile.width) // 2
        y = margin + r * (cell_h + spacing) + (cell_h - tile.height) // 2
        canvas.paste(tile, (x, y))
    return canvas


def save_image(img, path, quality=92):
    """Salva in PNG o JPEG, secondo l'estensione, senza sovrascrivere. Restituisce il percorso usato."""
    buf = io.BytesIO()
    if path.lower().endswith(".png"):
        img.save(buf, "PNG", optimize=True)
    else:
        _save_jpeg(buf, img.convert("RGB"), quality=quality)
    return write_new(path, buf.getvalue())


# ---------------------------------------------------------------- PDF

def build_pdf(paths, page="A4", margin_mm=10, weight="Medio", on_page=lambda number: None):
    """Un PDF con una foto per pagina, senza metadati. Restituisce i byte. Le foto si caricano una
    alla volta. on_page riceve il numero di pagine finite: se solleva un errore, il lavoro si ferma."""
    side, quality = PDF_WEIGHTS[weight]
    out, offsets = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n"), {}

    def add(number, head, stream=None):
        offsets[number] = len(out)
        out.extend(f"{number} 0 obj\n".encode())
        if stream is None:
            out.extend(f"<<{head}>>".encode())
        else:
            out.extend(f"<<{head}/Length {len(stream)}>>\nstream\n".encode() + stream + b"\nendstream")
        out.extend(b"\nendobj\n")

    for i, path in enumerate(paths):
        img = _flat_srgb(open_image(path, (side, side)))
        img.info = {}
        w, h = img.size
        point = 72 / 25.4
        if page == "A4":
            pw, ph = (210 * point, 297 * point) if h >= w else (297 * point, 210 * point)
            margin = margin_mm * point
        else:
            margin = margin_mm * point
            full_w, full_h = oriented_size(path)  # la pagina non dipende da quanto si comprime la foto
            unit = min(72 / 150, (MAX_PDF_SIDE - margin * 2) / max(full_w, full_h))
            pw, ph = full_w * unit + margin * 2, full_h * unit + margin * 2
        scale = min((pw - margin * 2) / w, (ph - margin * 2) / h)
        dw, dh = w * scale, h * scale
        first = 3 + i * 3
        add(first, f"/Type/Page/Parent 2 0 R/MediaBox[0 0 {pw:.2f} {ph:.2f}]/Contents {first + 1} 0 R"
                   f"/Resources<</XObject<</I {first + 2} 0 R>>>>")
        add(first + 1, "", f"q {dw:.2f} 0 0 {dh:.2f} {(pw - dw) / 2:.2f} {(ph - dh) / 2:.2f} cm /I Do Q".encode())
        add(first + 2, f"/Type/XObject/Subtype/Image/Width {w}/Height {h}/ColorSpace/DeviceRGB/BitsPerComponent 8"
                       "/Filter/DCTDecode", _encode(img, "JPEG", quality, None, None))
        on_page(i + 1)
    add(1, "/Type/Catalog/Pages 2 0 R")
    kids = " ".join(f"{3 + i * 3} 0 R" for i in range(len(paths)))
    add(2, f"/Type/Pages/Count {len(paths)}/Kids[{kids}]")
    start = len(out)
    out.extend(f"xref\n0 {len(offsets) + 1}\n0000000000 65535 f \n".encode())
    for number in sorted(offsets):
        out.extend(f"{offsets[number]:010} 00000 n \n".encode())
    out.extend(f"trailer\n<</Size {len(offsets) + 1}/Root 1 0 R>>\nstartxref\n{start}\n%%EOF\n".encode())
    return bytes(out)


# ---------------------------------------------------------------- rinomina

def sanitize(s):
    s = ILLEGAL_CHARS.sub("_", str(s))[:180].strip(" .")
    if s.split(".")[0].strip().upper() in RESERVED_NAMES:
        s = f"_{s}"
    return s or "file"


def free_target(path, taken, moving):
    """Primo nome libero. taken: nomi già assegnati nel lotto; moving: file del lotto, che
    lasceranno libero il loro posto. Entrambi contengono percorsi normcase; aggiorna taken."""
    for candidate in _numbered(path):
        key = os.path.normcase(candidate)
        if key not in taken and (key in moving or not os.path.exists(candidate)):
            taken.add(key)
            return candidate


def assign_targets(wanted, others=()):
    """wanted: [(file, nome desiderato)]. Restituisce [(file, nome libero)]. Chi ha già il nome giusto lo tiene,
    qualunque sia l'ordine; others: altri file dello stesso lotto, che libereranno il loro posto."""
    key = os.path.normcase
    settled = {key(p) for p, target in wanted if key(p) == key(target)}
    moving = ({key(p) for p, _ in wanted} | {key(p) for p in others}) - settled
    taken = set(settled)
    return [(p, target if key(p) in settled else free_target(target, taken, moving)) for p, target in wanted]


def _format_number(num, fmt):
    if fmt and not re.fullmatch(r"0?\d{1,2}d?", fmt):
        raise ValueError(tr("formato numero «{fmt}» non valido (esempio: {{n:03}})", fmt=fmt))
    return format(num, fmt) if fmt else str(num)


def _expand_pattern(pattern, path, stem, number):
    pattern = re.sub(r"\{(\w+)", lambda m: "{" + i18n.TOKENS.get(m.group(1), m.group(1)), pattern)
    folder = os.path.basename(os.path.dirname(path))
    ext = os.path.splitext(path)[1].lstrip(".")
    date = exif_date(path) if re.search(r"\{(data|ora)[:}]", pattern) else None
    size = oriented_size(path) if re.search(r"\{(larghezza|altezza)[:}]", pattern) else None

    def token(m):
        key, fmt = m.groups()
        return {"nome": lambda: stem,
                "n": lambda: _format_number(number, fmt),
                "data": lambda: date.strftime(fmt or "%Y-%m-%d"),
                "ora": lambda: date.strftime(fmt or "%H-%M-%S"),
                "cartella": lambda: folder,
                "ext": lambda: ext,
                "larghezza": lambda: str(size[0]),
                "altezza": lambda: str(size[1])}.get(key, lambda: m.group(0))()

    return re.sub(r"\{(\w+)(?::([^}]*))?\}", token, pattern)


def plan_rename(paths, pattern, start=1, case="Invariato", find="", replace="", batch=None):
    """Restituisce [(vecchio, nuovo)] senza toccare il disco. batch: tutti i file dell'operazione,
    quando paths ne è solo una parte (anteprima).
    Segnaposto: {nome} {n} {n:03} {data} {ora} {cartella} {ext} {larghezza} {altezza},
    anche in inglese: {name} {date} {time} {folder} {width} {height}"""
    change_case = {"minuscolo": str.lower, "MAIUSCOLO": str.upper, "Iniziali Maiuscole": str.title}.get(case, str)
    wanted = []
    for number, p in enumerate(paths, start):
        stem, ext = os.path.splitext(os.path.basename(p))
        if find:
            stem = stem.replace(find, replace)
        new_stem = _expand_pattern(pattern, p, stem, number) if pattern else stem
        target = os.path.join(os.path.dirname(p), sanitize(change_case(new_stem)) + ext.lower())
        wanted.append((p, target))
    return assign_targets(wanted, batch or ())


def _temporary(path):
    base, ext = os.path.splitext(path)
    return unique_path(f"{base}.__ren__{ext}")


def apply_rename(plan):
    """Esegue la rinomina in due fasi (evita collisioni a catena). Se un passaggio fallisce rimette
    i nomi originali e rilancia l'errore. Restituisce le coppie eseguite."""
    moves = []  # [originale, posizione attuale]
    with FILE_LOCK:
        try:
            staged = []
            for old, new in plan:
                if old != new:
                    tmp = _temporary(old)
                    os.rename(old, tmp)
                    moves.append([old, tmp])
                    staged.append((moves[-1], new))
            done = []
            for move, new in staged:
                new = unique_path(new)
                os.rename(move[1], new)
                move[1] = new
                done.append((move[0], new))
            return done
        except OSError as e:
            stuck = _rollback(moves)
            if stuck:
                names = ", ".join(tr("{now} (era {old})", now=os.path.basename(now), old=os.path.basename(old)) for old, now in stuck)
                raise OSError(tr("{e}. Nomi non ripristinati: {names}", e=e, names=names)) from e
            raise


def _rollback(moves):
    """Riporta ogni file al nome originale; restituisce [(originale, attuale)] per quelli bloccati."""
    parked, stuck = [], []
    for old, current in moves:
        try:
            tmp = _temporary(old)
            os.rename(current, tmp)
            parked.append((old, tmp))
        except OSError:
            stuck.append((old, current))
    for old, tmp in parked:
        try:
            os.rename(tmp, old)
        except OSError:
            stuck.append((old, tmp))
    return stuck
