"""Lettura delle foto con un modello vision su OpenRouter, più le regole delle carte PSA."""
import base64
import io
import json
import os
import re
import time

import requests

from . import core
from .i18n import tr

API_URL = "https://openrouter.ai/api/v1/chat/completions"
KEY_URL = "https://openrouter.ai/api/v1/key"
RETRY_STATUS = {429, 500, 502, 503, 504}
ATTEMPTS = 3

PROMPT = """Analizza questa foto di una carta collezionabile gradata PSA (slab).
Determina se è il FRONTE (si vede l'illustrazione della carta e l'etichetta PSA con nome, numero e voto)
oppure il RETRO (si vede il retro della carta / il retro dell'etichetta con il numero di certificazione).
Rispondi SOLO con un oggetto JSON, senza testo aggiuntivo:
{"side": "front" | "back", "name": "nome del Pokemon/personaggio o null", "number": "numero carta o null",
 "serial": "numero di certificazione PSA completo (solo cifre) o null", "grade": "voto PSA o null"}"""


class AIError(Exception):
    pass


def _encode(path, max_side=1600):
    img = core.open_image(path, (max_side, max_side))
    img = core.flatten(img)
    img.info = {}  # commenti e altri metadati non devono uscire dal PC
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88)
    return base64.b64encode(buf.getvalue()).decode()


def _request(method, url, api_key, timeout, payload=None):
    headers = {"Authorization": f"Bearer {api_key}", "X-Title": "Pixakeet"}
    for attempt in range(1, ATTEMPTS + 1):
        try:
            r = requests.request(method, url, headers=headers, json=payload, timeout=timeout, allow_redirects=False)
        except (requests.RequestException, UnicodeError) as e:
            # solo il tipo: il messaggio può contenere l'intestazione con la chiave
            raise AIError(tr("Connessione fallita ({name})", name=type(e).__name__)) from e
        if r.status_code not in RETRY_STATUS or attempt == ATTEMPTS:
            break
        time.sleep(2 ** attempt)
    if r.status_code == 401:
        raise AIError(tr("Chiave API non valida (401)"))
    if r.status_code != 200:
        raise AIError(f"API {r.status_code}: {r.text.replace(api_key, '•••')[:200]}")
    try:
        return r.json()
    except ValueError as e:
        raise AIError(tr("Risposta dell'API non leggibile")) from e


def _error_text(reply, api_key):
    """OpenRouter può rispondere 200 con dentro l'errore del modello."""
    error = reply.get("error") if isinstance(reply, dict) else None
    message = error.get("message") if isinstance(error, dict) else None
    return str(message).replace(api_key, "•••")[:200] if message else ""


def analyze(path, api_key, model, prompt=PROMPT, parse=None):
    """Invia una foto e restituisce i dati letti; senza prompt e parse riconosce una carta PSA."""
    if not api_key:
        raise AIError(tr("Chiave API OpenRouter mancante: inseriscila in Impostazioni."))
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{_encode(path)}"}},
        ]}],
        "temperature": 0,
    }
    reply = _request("POST", API_URL, api_key, 60, payload)
    try:
        text = reply["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError) as e:
        reason = _error_text(reply, api_key)
        raise AIError(f"API: {reason}" if reason else tr("Risposta dell'API senza contenuto")) from e
    if isinstance(text, list):  # alcuni modelli rispondono a pezzi
        text = "".join(part["text"] for part in text if isinstance(part, dict) and isinstance(part.get("text"), str))
    if not isinstance(text, str):
        raise AIError(tr("Risposta dell'API senza contenuto"))
    return (parse or parse_card)(text)


def parse_json(text):
    """Primo oggetto JSON della risposta, anche con altro testo intorno."""
    for m in re.finditer(r"\{", text):
        try:
            return json.JSONDecoder().raw_decode(text, m.start())[0]
        except (ValueError, RecursionError):
            continue
    raise AIError(tr("Risposta non valida: {text}", text=text[:120]))


def text_field(data, key):
    value = data.get(key)
    value = "" if value is None else str(value).strip()
    return "" if value.lower() in ("null", "none") else value


def clean_card_field(key, value):
    """Il testo viene da un modello che legge una foto, o dall'utente: si ripulisce prima dell'uso."""
    if key == "number":
        return re.sub(r"[^\w-]", "", value.split("/")[0])[:20] or None
    if key == "serial":
        return re.sub(r"[^0-9]", "", value)[:20] or None
    return value.strip()[:80 if key == "name" else 20] or None


def parse_card(text):
    data = parse_json(text)
    side = "back" if text_field(data, "side").lower().startswith(("b", "r")) else "front"
    return {"side": side} | {k: clean_card_field(k, text_field(data, k)) for k in ("name", "number", "serial", "grade")}


def test_key(api_key):
    if not api_key:
        raise AIError(tr("Inserisci prima una chiave"))
    reply = _request("GET", KEY_URL, api_key, 15)
    data = reply.get("data") if isinstance(reply, dict) else None
    return data if isinstance(data, dict) else {}


# ---------------------------------------------------------------- abbinamento e nomi

def _name_and_number(info):
    name = core.sanitize(info.get("name") or "Unknown").replace(" ", "_")
    return f"{name}_{info.get('number') or '000'}"


def card_stem(info):
    return f"{_name_and_number(info)}_{(info.get('serial') or '000')[-3:].zfill(3)}"


def collage_name(info):
    return f"{_name_and_number(info)}_{info.get('serial') or '000'}.jpg"


def group_cards(results):
    """results: {path: info}. Raggruppa per seriale; un retro senza nome eredita i dati dal fronte.
    Le foto doppie della stessa faccia diventano voci a parte, senza coppia.
    Restituisce lista di dict {front, back, info}."""
    cards = {}
    unpaired = []
    for path, info in results.items():
        side = info["side"]
        if not info.get("serial"):
            unpaired.append((path, side, info))
            continue
        card = cards.setdefault(info["serial"], {"front": None, "back": None, "info": {}})
        double = bool(card[side])
        if double:
            unpaired.append((path, side, info))
        else:
            card[side] = path
        for k in ("name", "number", "serial", "grade"):
            if info.get(k) and (not card["info"].get(k) or side == "front" and not double):
                card["info"][k] = info[k]
    # una doppia tiene i dati propri e prende dalla sua carta solo quelli che le mancano
    return list(cards.values()) + [{"front": None, "back": None, side: path,
                                    "info": {**cards.get(info.get("serial"), {}).get("info", {}), **{k: v for k, v in info.items() if v}}}
                                   for path, side, info in unpaired]


def plan_card_rename(cards):
    """Restituisce [(vecchio, nuovo)] con i nomi Nome_Numero_XXX_front / _back."""
    moving = {os.path.normcase(c[side]) for c in cards for side in ("front", "back") if c[side]}
    plan, taken = [], set()
    for card in cards:
        info = dict(card["info"])
        if card["back"] and not card["front"] and not info.get("name") and info.get("serial"):
            info.update(find_front_in_folder(card["back"], info["serial"]) or {})
        stem = card_stem(info)
        for side in ("front", "back"):
            src = card[side]
            if src:
                ext = os.path.splitext(src)[1].lower()
                target = os.path.join(os.path.dirname(src), f"{stem}_{side}{ext}")
                plan.append((src, core.free_target(target, taken, moving)))
    return plan


def find_front_in_folder(back_path, serial):
    """Retro senza fronte nel lotto: cerca nella cartella un file *_XXX_front già rinominato.
    Se più carte diverse hanno le stesse tre cifre finali non sceglie."""
    last3 = serial[-3:].zfill(3)
    found = set()
    for f in os.listdir(os.path.dirname(os.path.abspath(back_path))):
        parts = os.path.splitext(f)[0].split("_")
        if len(parts) >= 4 and parts[-1] == "front" and parts[-2] == last3 and core.is_image(f):
            found.add(("_".join(parts[:-3]), parts[-3]))
    if len(found) != 1:
        return None
    name, number = found.pop()
    return {"name": name, "number": number}
