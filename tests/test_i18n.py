"""Traduzioni complete e segnaposto nelle due lingue."""
import ast
import json
import string
from pathlib import Path

import pytest
from PIL import Image

from pixakeet import core, i18n, recipes, recognize, settings, ui

SOURCES = sorted(Path(i18n.__file__).parent.glob("*.py"))
TRANSLATING = {"tr", "_section", "_labeled"}
SAME = {"PDF", "KB", "px", "HEIC · JPG · PNG · WEBP · AVIF · TIFF · BMP · GIF"}


def fields(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def used_texts():
    for source in SOURCES:
        for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", "")) in TRANSLATING:
                branches = [b for a in node.args for b in ((a.body, a.orelse) if isinstance(a, ast.IfExp) else (a,))]
                yield from (b.value for b in branches if isinstance(b, ast.Constant) and isinstance(b.value, str))


def test_every_text_has_an_english_version():
    texts = set(used_texts()) | {t for _, *names in ui.PAGES for t in names} | set(recipes.BUILTIN)
    for kind in recognize.KINDS.values():
        texts |= {kind.label, kind.hint, *(label for _, label in kind.fields)}
    for choices in (*recipes.CHOICES.values(), core.LAYOUTS, core.FITS, core.CASES, core.PDF_PAGES, core.PDF_WEIGHTS):
        texts |= {c for c in choices if isinstance(c, str) and any(ch.islower() for ch in c)}
    assert len(texts) > 200
    assert not sorted(texts - i18n.EN.keys() - SAME)


@pytest.mark.parametrize("text", i18n.EN)
def test_translations_keep_the_same_values(text):
    english = i18n.EN[text]
    for version in english if isinstance(english, tuple) else (english,):
        assert version and (fields(version) == fields(text) or {i18n.TOKENS.get(f, f) for f in fields(version)} == fields(text)
                            or "{autore}" in text or (isinstance(english, tuple) and fields(text) - fields(version) == {"n"}))


def test_english_is_the_default(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "PATH", str(tmp_path / "s.json"))
    monkeypatch.setattr(settings, "OLD_PATH", str(tmp_path / "old.json"))
    assert settings.load()["language"] == "en"
    for saved, expected in (("it", "it"), ("fr", "en"), (3, "en")):
        (tmp_path / "s.json").write_text(json.dumps({"language": saved}))
        assert settings.load()["language"] == expected


def test_singular_and_plural():
    i18n.use("en")
    assert i18n.tr("✓ {n} foto lette", n=1) == "✓ 1 photo read"
    assert i18n.tr("✓ {n} foto lette", n=0) == "✓ 0 photos read"


@pytest.mark.parametrize("language", i18n.LANGUAGES)
def test_placeholders_work_in_both_languages(tmp_path, language):
    i18n.use(language)
    path = tmp_path / "a.jpg"
    Image.new("RGB", (30, 20)).save(path)
    for pattern in ("{nome}_{cartella}_{larghezza}x{altezza}", "{name}_{folder}_{width}x{height}"):
        assert core.plan_rename([str(path)], pattern)[0][1].endswith(f"a_{tmp_path.name}_30x20.jpg")
    assert len(core.plan_rename([str(path)], "{date:%Y}")[0][1]) == len(str(tmp_path)) + len("/2026.jpg")
    info = {"titolo": "Lamp", "marca": None, "colore": "Red", "misura": None}
    for pattern in ("{titolo}_{marca}_{colore}_{originale}", "{title}_{brand}_{color}_{original}"):
        assert recognize.plan(recognize.ITEM, {str(path): info}, pattern)[0][1].endswith("Lamp_Red_a.jpg")
        assert len(recognize.missing(recognize.ITEM, info, pattern)) == 1


def test_own_field_wins_over_a_known_placeholder(tmp_path):
    kind = recognize.custom("a book", "title, titolo, original")
    assert [k for k, _ in kind.fields] == ["title", "titolo"]
    info = {"title": "Dune", "titolo": None}
    assert recognize.plan(kind, {str(tmp_path / "x.jpg"): info}, "{title}_{titolo}")[0][1].endswith("Dune.jpg")


def test_question_follows_the_language_but_saved_readings_stay_valid():
    italian = recognize.ITEM.question
    i18n.use("en")
    assert italian != recognize.ITEM.question and "Look at this photo" in recognize.ITEM.question
    assert recognize.custom("a", "b").signature == recognize.custom("a", "b").signature
    assert recognize.PSA.question == recognize.PSA.prompt


def test_builtin_recipe_names_are_reserved_in_both_languages():
    for name in ("per un sito", "For a website"):
        with pytest.raises(ValueError):
            recipes.check_name(name)
