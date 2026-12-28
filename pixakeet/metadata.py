"""Pulizia dei metadati a livello di contenitore: i dati immagine non vengono ricompressi."""
import re
import struct
import zlib

from PIL import Image

from .i18n import tr

GPS_IFD = 0x8825
XMP_TAG = 700  # XMP dentro l'EXIF, posizione abituale nei TIFF
ORIENTATION = 0x0112
EXIF_IFD = 0x8769
T = Image.Transpose
TURNS = {2: T.FLIP_LEFT_RIGHT, 3: T.ROTATE_180, 4: T.FLIP_TOP_BOTTOM, 5: T.TRANSPOSE, 6: T.ROTATE_270, 7: T.TRANSVERSE, 8: T.ROTATE_90}
# dati di Photoshop e IPTC dentro i TIFF: livelli, didascalie e luoghi, non dati di scatto
EDITOR_TAGS = (33723, 34377, 37724)

EXIF_PREFIX = b"Exif\x00\x00"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_KEEP_CHUNKS = {b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"cICP", b"sBIT",
                   b"bKGD", b"pHYs", b"acTL", b"fcTL", b"fdAT", b"mDCV", b"cLLI"}
# tag TIFF che descrivono la struttura del file sorgente: copiarli in un altro file lo descrive male
STRUCTURAL_TAGS = {254, 255, 256, 257, 258, 259, 262, 266, 273, 277, 278, 279, 284, 317, 320, 322, 323,
                   324, 325, 330, 338, 339, 347, 512, 513, 514, 529, 530, 531, 532, XMP_TAG, 34675}
GIF_KEEP_APPS = {b"NETSCAPE2.0", b"ANIMEXTS1.0"}  # contatori di ripetizione dell'animazione


def drop_structural(exif):
    for tag in STRUCTURAL_TAGS & set(exif):
        del exif[tag]
    return exif


def clean_exif(exif, mode):
    """Blocco EXIF da conservare: in 'gps' tutto tranne la posizione, in 'all' solo l'orientamento.
    Restituisce i byte TIFF senza prefisso, vuoti se non resta nulla."""
    if mode == "gps":
        exif.pop(GPS_IFD, None)
        exif.pop(XMP_TAG, None)
        kept = exif
    else:
        kept = Image.Exif()
        if exif.get(ORIENTATION, 1) in range(2, 9):
            kept[ORIENTATION] = exif[ORIENTATION]
    return kept.tobytes().removeprefix(EXIF_PREFIX) if len(kept) else b""


def strip_container(data, fmt, exif, mode):
    """Restituisce i byte ripuliti, oppure None se il formato va ricodificato."""
    handler = {"JPEG": _strip_jpeg, "MPO": _strip_jpeg, "PNG": _strip_png,
               "WEBP": _strip_webp, "GIF": _strip_gif}.get(fmt)
    return handler(data, clean_exif(exif, mode), mode) if handler else None


# ---------------------------------------------------------------- JPEG

def _jpeg_segments(data):
    """Divide un JPEG in (marker, bytes) fino allo SOS; restituisce anche la posizione dello SOS."""
    if data[:2] != b"\xff\xd8":
        raise ValueError(tr("Non è un JPEG"))
    pos, segs = 2, []
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(tr("JPEG corrotto"))
        marker = data[pos + 1]
        if marker == 0xFF:  # byte di riempimento ammesso dallo standard
            pos += 1
            continue
        if marker == 0xDA:
            return segs, pos
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            raise ValueError(tr("JPEG corrotto"))
        segs.append((marker, data[pos:pos + 2 + length]))
        pos += 2 + length
    raise ValueError(tr("JPEG senza dati immagine"))


def _jpeg_end(data, pos):
    """Posizione subito dopo l'EOI dell'immagine principale. Ciò che segue (video delle foto
    animate, immagini secondarie MPF) porta metadati propri, posizione compresa."""
    while True:
        pos = data.find(b"\xff", pos)
        if pos < 0 or pos + 1 >= len(data):
            return len(data)
        marker = data[pos + 1]
        if marker == 0xD9:
            return pos + 2
        if marker == 0xFF:
            pos += 1
        elif marker == 0x00 or 0xD0 <= marker <= 0xD7:
            pos += 2
        else:
            if pos + 4 > len(data):
                return len(data)
            pos += 2 + struct.unpack(">H", data[pos + 2:pos + 4])[0]


def has_attached_media(data):
    """Un JPEG con un video (foto animate) o un'altra immagine in coda. Non contano i pochi byte che
    alcune fotocamere aggiungono a ogni scatto."""
    try:
        tail = data[_jpeg_end(data, _jpeg_segments(data)[1]):]
    except (ValueError, struct.error):
        return False
    return tail[4:8] == b"ftyp" or b"ftypmp4" in tail or b"ftypisom" in tail or b"\xff\xd8\xff" in tail


# coordinate nei video: ©xyz, 4 byte di lunghezza e lingua, poi «+45.12…». Il solo marchio capita anche per caso
VIDEO_LOCATION = re.compile(rb"\xa9xyz.{4}[+-]\d", re.DOTALL)
TIFF_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8}


def _without_gps(tiff):
    """Toglie posizione e XMP dal blocco EXIF senza spostare il resto: le note del produttore contengono
    posizioni assolute, e riscrivendo il blocco diventerebbero illeggibili. None se il blocco è anomalo."""
    order = {b"II*\x00": "<", b"MM\x00*": ">"}.get(tiff[:4])
    if not order:
        return None
    data = bytearray(tiff)

    def number(kind, at):
        return struct.unpack_from(order + kind, data, at)[0]

    def wipe(at, size):
        if at + size > len(data):
            raise ValueError
        data[at:at + size] = bytes(size)

    def wipe_value(entry):
        size = TIFF_SIZES.get(number("H", entry + 2), 1) * number("I", entry + 4)
        if size > 4:
            wipe(number("I", entry + 8), size)

    try:
        ifd = number("I", 4)
        total = number("H", ifd)
        entries = [ifd + 2 + i * 12 for i in range(total)]
        end = ifd + 2 + total * 12
        following = bytes(data[end:end + 4])
        kept = []
        for entry in entries:
            tag = number("H", entry)
            if tag == GPS_IFD:
                gps = number("I", entry + 8)
                count = number("H", gps)
                for i in range(count):
                    wipe_value(gps + 2 + i * 12)
                wipe(gps, 2 + count * 12)
            elif tag == XMP_TAG:
                wipe_value(entry)
            else:
                kept.append(entry)
        body = struct.pack(order + "H", len(kept)) + b"".join(bytes(data[e:e + 12]) for e in kept) + following
        wipe(ifd, 2 + total * 12 + len(following))
        data[ifd:ifd + len(body)] = body
        check = Image.Exif()
        check.load(EXIF_PREFIX + bytes(data))
        return None if GPS_IFD in check or XMP_TAG in check else bytes(data)
    except (ValueError, struct.error, SyntaxError):
        return None


def _keep_jpeg_segment(marker, body, mode):
    if marker == 0xE1:  # l'EXIF viene riscritto a parte; l'XMP esprime la posizione in troppi modi per filtrarlo
        return False
    if marker == 0xE2:
        return body.startswith(b"ICC_PROFILE\x00")
    if mode == "gps" and marker != 0xEB:  # APP11: provenienza C2PA, può contenere la posizione
        return True
    if marker == 0xE0:
        return body.startswith(b"JFIF\x00")
    if marker == 0xEE:
        return body.startswith(b"Adobe")  # serve a decodificare i colori
    return not (0xE3 <= marker <= 0xEF or marker == 0xFE)


def _strip_jpeg(data, exif, mode):
    segs, start = _jpeg_segments(data)
    scan = data[start:_jpeg_end(data, start)]
    if mode == "gps" and exif:
        original = next((seg[4 + len(EXIF_PREFIX):] for marker, seg in segs if marker == 0xE1 and seg[4:].startswith(EXIF_PREFIX)), b"")
        exif = _without_gps(original) or exif
    kept = [seg for marker, seg in segs if _keep_jpeg_segment(marker, seg[4:], mode)]
    if exif:
        payload = EXIF_PREFIX + exif
        if len(payload) + 2 > 0xFFFF:
            raise ValueError(tr("Blocco EXIF troppo grande per un JPEG"))
        at = 1 if kept and kept[0][1] == 0xE0 else 0
        kept.insert(at, b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload)
    return b"\xff\xd8" + b"".join(kept) + scan


# ---------------------------------------------------------------- PNG

def _png_chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def _strip_png(data, exif, mode):
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError(tr("PNG corrotto"))
    out, pos = [PNG_SIGNATURE], len(PNG_SIGNATURE)
    while pos + 12 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind, end = data[pos + 4:pos + 8], pos + 12 + length
        if end > len(data):
            raise ValueError(tr("PNG corrotto"))
        body = data[pos + 8:end - 4]
        # XMP ed EXIF possono stare in blocchi di testo, anche compressi: in 'gps' resta solo il testo semplice
        plain_text = kind == b"tEXt" and b"profile" not in body[:80] and b"GPS" not in body and b"xmp" not in body[:80].lower()
        if kind in PNG_KEEP_CHUNKS or (mode == "gps" and (plain_text or kind == b"tIME")):
            out.append(data[pos:end])
        if kind == b"IHDR" and exif:
            out.append(_png_chunk(b"eXIf", exif))
        pos = end
        if kind == b"IEND":
            return b"".join(out)
    raise ValueError(tr("PNG corrotto"))


# ---------------------------------------------------------------- WEBP

def _strip_webp(data, exif, mode):
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError(tr("WEBP corrotto"))
    chunks, pos = [], 12
    limit = min(len(data), 8 + struct.unpack("<I", data[4:8])[0])
    while pos + 8 <= limit:
        size = struct.unpack("<I", data[pos + 4:pos + 8])[0]
        if pos + 8 + size > limit:
            raise ValueError(tr("WEBP corrotto"))
        chunks.append((data[pos:pos + 4], data[pos + 8:pos + 8 + size]))
        pos += 8 + size + (size & 1)
    if not chunks:
        raise ValueError(tr("WEBP corrotto"))
    if chunks[0][0] != b"VP8X":  # file semplice: non può contenere metadati
        return data[:limit]
    out = []
    for kind, body in chunks:
        if kind == b"VP8X":
            flags = body[0] & ~0x0C  # bit EXIF e XMP
            body = bytes([flags | (0x08 if exif else 0)]) + body[1:]
        elif kind not in (b"ICCP", b"ANIM", b"ANMF", b"ALPH", b"VP8 ", b"VP8L"):
            continue
        out.append((kind, body))
    if exif:
        out.append((b"EXIF", exif))
    payload = b"WEBP" + b"".join(k + struct.pack("<I", len(b)) + b + b"\x00" * (len(b) & 1) for k, b in out)
    return b"RIFF" + struct.pack("<I", len(payload)) + payload


# ---------------------------------------------------------------- GIF

def _gif_blocks_end(data, pos):
    while data[pos]:
        pos += 1 + data[pos]
    return pos + 1


def _color_table_size(flags):
    return 3 * 2 ** ((flags & 7) + 1) if flags & 0x80 else 0


def _strip_gif(data, exif, mode):
    try:
        pos = 13 + _color_table_size(data[10])
        out = [data[:pos]]
        while data[pos] != 0x3B:
            start = pos
            if data[pos] == 0x21:
                label = data[pos + 1]
                pos = _gif_blocks_end(data, pos + 2)
                if label == 0xFE or (label == 0xFF and data[start + 3:start + 14] not in GIF_KEEP_APPS):
                    continue
            elif data[pos] == 0x2C:
                pos = _gif_blocks_end(data, pos + 11 + _color_table_size(data[pos + 9]))
            else:
                raise ValueError(tr("GIF corrotto"))
            out.append(data[start:pos])
    except IndexError:
        raise ValueError(tr("GIF corrotto")) from None
    return b"".join(out) + b"\x3b"


# ---------------------------------------------------------------- ricodifica

def reencode_clean(img, mode, save):
    """TIFF, HEIC, AVIF e BMP: riscrive tutte le pagine con parametri che non portano metadati.
    save(frames, params) riceve le pagine già ripulite."""
    icc = img.info.get("icc_profile")
    compression = img.info.get("compression")
    dpi = img.info.get("dpi")
    primary = img.tell()
    exif, turn = b"", None
    frames, durations = [], []
    for i in range(getattr(img, "n_frames", 1)):
        img.seek(i)
        img.load()
        if i == 0:
            tags = drop_structural(img.getexif())
            if img.format == "TIFF":
                tags.pop(ORIENTATION, None)  # Pillow ha già ruotato i pixel
            elif img.format == "AVIF" and getattr(img, "n_frames", 1) > 1:
                turn = TURNS.get(tags.pop(ORIENTATION, 1))  # l'encoder va in crash con animazione e orientamento insieme
            exif = clean_exif(tags, mode)
            linked = EXIF_IFD in tags and mode == "gps"
        frame = img.copy() if turn is None else img.transpose(turn)
        frame.info = {k: v for k, v in img.info.items() if k == "transparency"}
        frames.append(frame)
        durations.append(img.info.get("duration", 0))
    params = {}
    if exif:
        params["exif"] = EXIF_PREFIX + exif
    if icc:
        params["icc_profile"] = icc
    if img.format == "TIFF":
        lossless = {"tiff_lzw", "tiff_deflate", "tiff_adobe_deflate", "packbits", "group3", "group4"}
        params["compression"] = compression if compression in lossless else "tiff_adobe_deflate"
        if linked:  # libtiff, che comprime, rifiuta i dati di scatto; senza compressione scrive Pillow
            params["compression"] = "raw"
        if dpi:
            params["dpi"] = dpi
    if len(frames) > 1 and img.format == "HEIF":
        params["primary_index"] = primary
    if len(frames) > 1 and img.format == "AVIF":
        params["duration"] = durations
    return save(frames, params)


def bits_per_channel(img, data):
    if img.format == "TIFF":
        bits = max(img.tag_v2.get(258, (8,)))
        return bits if img.mode in ("RGB", "RGBA", "RGBX", "CMYK") else 8
    if img.format == "AVIF":
        at = data.find(b"av1C")
        return 10 if 0 <= at < len(data) - 6 and data[at + 6] & 0x40 else 8
    return img.info.get("bit_depth", 8) if img.format == "HEIF" else 8


def has_embedded_gps(data):
    """Cerca la posizione anche fuori dall'EXIF (XMP, immagini secondarie, video allegati)."""
    return b"GPSLatitude" in data or b"geo:lat" in data or bool(VIDEO_LOCATION.search(data))
