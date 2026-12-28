import json
import os

import pytest

from pixakeet import ai, dpapi, recipes, recognize, settings
from pixakeet.recognize import ITEM, PSA, RECEIPT


def names(plan):
    return [os.path.basename(new) for _, new in plan]


# ---------------------------------------------------------------- schede e nomi

def test_reply_is_cleaned_and_unknown_keys_are_dropped():
    reply = json.dumps({"data": "2026-12-01", "emittente": " Bar: <Sport> ", "tipo": None, "totale": 12.5, "altro": "x"})
    assert RECEIPT.parse(reply) == {"data": "2026-12-01", "emittente": "Bar Sport", "tipo": None, "totale": "12.5"}


def test_names_skip_missing_values_with_their_separator(tmp_path):
    a, b, c = (str(tmp_path / n) for n in ("a.jpg", "b.JPG", "c.jpg"))
    info = {"titolo": "Giacca", "marca": None, "colore": "blu notte", "misura": None}
    empty = dict.fromkeys(info)
    assert names(recognize.plan(ITEM, {a: info, b: info, c: empty})) == ["Giacca_blu_notte.jpg", "Giacca_blu_notte_1.jpg", "c.jpg"]
    assert names(recognize.plan(ITEM, {a: info}, "{marca} - {originale} ({colore})")) == ["a (blu_notte).jpg"]


def test_a_value_cannot_leave_the_folder(tmp_path):
    src = str(tmp_path / "a.jpg")
    info = ITEM.parse(json.dumps({"titolo": "..\\..\\evil/../x", "marca": "CON"}))
    (_, new), = recognize.plan(ITEM, {src: info})
    assert os.path.dirname(new) == str(tmp_path)


def test_skipped_files_keep_their_name(tmp_path):
    f, b = str(tmp_path / "1.jpg"), str(tmp_path / "2.jpg")
    front = {"side": "front", "name": "Mew", "number": "151", "serial": "12345678", "grade": "10"}
    cards = {f: front, b: {"side": "back", "name": None, "number": None, "serial": "12345678", "grade": None}}
    assert names(recognize.plan(PSA, cards, skip={f})) == ["Mew_151_678_back.jpg"]


def test_custom_kind():
    kind = recognize.custom(" copertina  di un libro ", "Titolo, Anno di uscita, titolo,, originale")
    assert kind.fields == (("titolo", "Titolo"), ("anno_di_uscita", "Anno di uscita"))
    assert kind.pattern == "{titolo}_{anno_di_uscita}" and "copertina di un libro" in kind.prompt
    assert kind.signature != recognize.custom("un disco", "titolo, anno di uscita").signature
    for subject, fields in (("", "a"), ("x", " , "), ("x", "a,b,c,d,e,f,g,h,i")):
        with pytest.raises(ValueError):
            recognize.custom(subject, fields)


def test_missing_lists_only_what_the_name_needs():
    info = {"data": None, "emittente": "Bar", "tipo": None, "totale": "3"}
    assert recognize.missing(RECEIPT, info) == ["Data"]
    assert recognize.missing(RECEIPT, info, "{emittente}") == []


# ---------------------------------------------------------------- analisi salvate

def test_memory_survives_a_restart_and_a_rename(tmp_path):
    photo = tmp_path / "a.jpg"
    photo.write_bytes(b"foto")
    memory = recognize.Memory(str(tmp_path / "m" / "r.json"))
    info = {"titolo": "Vaso", "marca": None, "colore": "verde", "misura": None}
    memory.put(recognize.digest(photo), ITEM, info)
    memory.save()
    assert not dpapi.AVAILABLE or "Vaso" not in open(memory.path, encoding="utf-8").read()
    moved = photo.rename(tmp_path / "b.jpg")
    again = recognize.Memory(memory.path)
    assert again.get(recognize.digest(moved), ITEM) == info
    assert again.get(recognize.digest(moved), RECEIPT) is None
    assert again.clear() == 1 and not os.path.exists(memory.path)


def test_memory_is_bounded(tmp_path, monkeypatch):
    monkeypatch.setattr(recognize, "MAX_REMEMBERED", 2)
    memory = recognize.Memory(str(tmp_path / "r.json"))
    for d in ("a", "b", "a", "c"):
        memory.put(d, ITEM, {})
    assert list(memory.items) == ["a", "c"]


@pytest.mark.parametrize("content", ["", "[]", "{rotto", '{"a": 3}', '{"protected": "!!"}', '{"protected": 5}', '{"a": {"psa": {"side": 4}}}',
                                     '{"a": {"psa": {"side": "su", "name": "x", "number": "1", "serial": "2", "grade": "3"}}}'])
def test_damaged_memory_is_ignored(tmp_path, content):
    (tmp_path / "r.json").write_text(content, encoding="utf-8")
    assert recognize.Memory(str(tmp_path / "r.json")).get("a", PSA) is None


# ---------------------------------------------------------------- ricette

def test_builtin_recipes_are_valid():
    for name in recipes.BUILTIN:
        values = recipes.builtin(name)
        assert recipes.clean(values) == recipes.DEFAULTS | values


def test_damaged_recipe_falls_back_to_defaults():
    assert recipes.clean({"quality": 7, "crop": "7:7", "resize_value": -3, "x": 1}) == recipes.DEFAULTS
    assert recipes.clean(None) == recipes.DEFAULTS
    assert "delete_original" not in recipes.DEFAULTS


def test_recipe_names():
    assert recipes.check_name("  Il  mio sito ") == "Il mio sito"
    for bad in ("", "  ", "x" * 31, "annuncio"):
        with pytest.raises(ValueError):
            recipes.check_name(bad)


def test_psa_prompt_and_rules_are_unchanged():
    assert PSA.prompt is ai.PROMPT and PSA.clean("number", "151/165") == "151" and PSA.clean("serial", "PSA 12-3") == "123"
    assert settings.DEFAULTS["recipes"] == {}
