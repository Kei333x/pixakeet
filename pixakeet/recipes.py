"""Ricette di «Prepara»: quelle pronte, quelle salvate dall'utente e il controllo dei loro valori."""
from dataclasses import asdict

from . import core, i18n, settings
from .i18n import tr

MAX_NAME = 30
NOT_SAVED = ("subfolder", "delete_original")  # eliminare gli originali si sceglie ogni volta

DEFAULTS = {k: v for k, v in asdict(core.ConvertOptions()).items() if k not in NOT_SAVED}
CHOICES = {
    "out_format": core.OUTPUT_FORMATS, "quality": range(40, 101), "crop": core.CROPS, "crop_mode": core.CROP_MODES,
    "resize_mode": core.RESIZE_MODES, "resize_value": range(1, 100_001), "max_kb": range(10_000_001),
    "metadata": core.METADATA_MODES, "watermark_pos": core.WATERMARK_POSITIONS, "watermark_opacity": range(10, 101),
}

BUILTIN = {
    "Apri ovunque": dict(out_format="JPG", quality=95, resize_mode="Nessuno", metadata="Mantieni"),
    "Per un sito": dict(out_format="WEBP", quality=80, resize_mode="Lato lungo", resize_value=1920, metadata="Rimuovi tutti"),
    "Da allegare": dict(out_format="JPG", quality=75, resize_mode="Lato lungo", resize_value=1280, max_kb=500,
                        metadata="Rimuovi GPS"),
    "Da pubblicare": dict(out_format="JPG", quality=90, resize_mode="Larghezza", resize_value=1080, metadata="Rimuovi tutti"),
    "Annuncio": dict(out_format="JPG", quality=85, resize_mode="Lato lungo", resize_value=1600, metadata="Rimuovi tutti"),
}


def clean(saved):
    """Valori completi e validi, anche da un file di impostazioni vecchio o modificato a mano."""
    return settings.merge(saved, DEFAULTS, CHOICES)


def builtin(name):
    """Una ricetta pronta decide formato, misure e metadati; filigrana e destinazione restano com'erano."""
    base = {k: DEFAULTS[k] for k in ("crop", "crop_mode", "resize_value", "max_kb")}
    return base | BUILTIN[name]


def check_name(name):
    """Nome ripulito, oppure ValueError con il motivo."""
    name = " ".join(name.split())
    if not name:
        raise ValueError(tr("scrivi un nome per la ricetta"))
    if len(name) > MAX_NAME:
        raise ValueError(tr("il nome può avere al massimo {n} caratteri", n=MAX_NAME))
    if name.casefold() in (n.casefold() for it in BUILTIN for n in (it, i18n.EN[it])):
        raise ValueError(tr("«{name}» è già una ricetta pronta: scegli un altro nome", name=name))
    return name
