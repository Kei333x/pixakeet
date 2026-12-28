"""Impostazioni persistenti in %APPDATA%\\Pixakeet\\settings.json."""
import copy
import json
import os

from . import core, dpapi, i18n

HOME = os.environ.get("APPDATA", os.path.expanduser("~"))
DIR = os.path.join(HOME, "Pixakeet")
PATH = os.path.join(DIR, "settings.json")
# Fino alla 1.1 l'app si chiamava Photo Suite: finché non si salva con il nome nuovo si legge da lì.
# La cartella vecchia non viene toccata, così la versione precedente continua a funzionare.
OLD_PATH = os.path.join(HOME, "PhotoSuite", "settings.json")
DEFAULT_MODEL = "google/gemini-2.5-flash"

DEFAULTS = {
    "api_key": "",
    "model": DEFAULT_MODEL,
    "appearance": "dark",
    "language": i18n.DEFAULT,
    "recursive": False,
    "convert": {},
    "recipes": {},
    "recognize": {},
    "collage": {},
    "pdf": {},
}


def merge(saved, defaults, choices=None):
    """Valori salvati sopra i predefiniti; scarta quelli di tipo sbagliato o fuori elenco,
    così un file modificato a mano non impedisce l'avvio."""
    out = copy.deepcopy(defaults)
    for key, value in (saved.items() if isinstance(saved, dict) else ()):
        if key in defaults and type(value) is type(defaults[key]) and (
                key not in (choices or {}) or value in choices[key]):
            out[key] = value
    return out


def load():
    """Un file illeggibile non impedisce l'avvio; "unreadable" ricorda a save di metterlo da parte."""
    unreadable = False
    try:
        saved = json.loads(core.read_text(PATH if os.path.exists(PATH) else OLD_PATH))
    except (OSError, ValueError):
        saved, unreadable = {}, os.path.exists(PATH)
    data = merge(saved, DEFAULTS, {"appearance": ("dark", "light"), "language": tuple(i18n.LANGUAGES)})
    protected = saved.get("api_key_protected") if isinstance(saved, dict) else None
    if protected and dpapi.AVAILABLE:
        try:
            data["api_key"] = dpapi.unprotect(protected)
        except (OSError, ValueError, TypeError):
            data["api_key_protected"] = protected  # di un altro PC o account: resta finché non se ne inserisce una
    if not data["api_key"]:
        data["api_key"] = os.environ.get("OPENROUTER_API_KEY", "")
    if unreadable:
        data["unreadable"] = True
    return data


def save(data):
    if data.pop("unreadable", False):
        core.set_aside(PATH)
    data = dict(data)
    key = data.get("api_key", "")
    if key == os.environ.get("OPENROUTER_API_KEY", ""):
        data["api_key"] = ""
    elif key and dpapi.AVAILABLE:
        data["api_key"] = ""
        data["api_key_protected"] = dpapi.protect(key)
    os.makedirs(DIR, exist_ok=True)
    core.replace_file(PATH, json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8"))
