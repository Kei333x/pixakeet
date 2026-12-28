import json

import pytest
import requests
from PIL import Image

from pixakeet import ai, dpapi, settings


class Reply:
    def __init__(self, status=200, body=None, text=""):
        self.status_code, self._body, self.text = status, body, text

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


def card(side, serial="12345678", name="Pikachu", number="25"):
    return {"side": side, "serial": serial, "name": name, "number": number, "grade": "10"}


@pytest.fixture
def photo(tmp_path):
    path = tmp_path / "a.jpg"
    Image.new("RGB", (60, 40), "red").save(path, comment=b"SEGRETO")
    return str(path)


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(ai.time, "sleep", lambda s: None)


# ---------------------------------------------------------------- risposte dell'API

def test_parse_card_cleans_every_field():
    info = ai.parse_card('Ecco: ```json\n{"side":"Back","name":" Mew ","number":"151/165","serial":"PSA 0123-4567","grade":9}```')
    assert info == {"side": "back", "name": "Mew", "number": "151", "serial": "01234567", "grade": "9"}
    assert ai.parse_card('{"side":null,"name":"null","number":4,"serial":12345,"grade":null}') == {
        "side": "front", "name": None, "number": "4", "serial": "12345", "grade": None}


@pytest.mark.parametrize("text", ["", "niente", "{rotto", "{a: b}", "[1]"])
def test_parse_card_rejects_garbage(text):
    with pytest.raises(ai.AIError):
        ai.parse_card(text)


@pytest.mark.parametrize("body", [None, {}, {"choices": []}, {"choices": [{"message": {"content": None}}]}])
def test_malformed_replies_become_readable_errors(photo, monkeypatch, body):
    monkeypatch.setattr(requests, "request", lambda *a, **k: Reply(body=body))
    with pytest.raises(ai.AIError):
        ai.analyze(photo, "k", "m")


def test_temporary_errors_are_retried(photo, monkeypatch):
    good = Reply(body={"choices": [{"message": {"content": json.dumps(card("front"))}}]})
    replies = [Reply(429), Reply(503), good]
    monkeypatch.setattr(requests, "request", lambda *a, **k: replies.pop(0))
    assert ai.analyze(photo, "k", "m")["name"] == "Pikachu"


def test_auth_errors_are_not_retried(monkeypatch):
    calls = []
    monkeypatch.setattr(requests, "request", lambda *a, **k: calls.append(1) or Reply(401))
    with pytest.raises(ai.AIError, match="401"):
        ai.test_key("k")
    assert len(calls) == 1


def test_key_never_appears_in_errors():
    with pytest.raises(ai.AIError) as e:
        ai.test_key("sk-segreta\n")
    assert "segreta" not in str(e.value)


def test_uploaded_photo_has_no_metadata(photo):
    import base64
    assert b"SEGRETO" not in base64.b64decode(ai._encode(photo))


# ---------------------------------------------------------------- abbinamento

def test_duplicate_side_is_not_dropped():
    cards = ai.group_cards({"f1": card("front"), "f2": card("front"), "b": card("back", name=None)})
    assert sorted(c[s] for c in cards for s in ("front", "back") if c[s]) == ["b", "f1", "f2"]
    assert sum(1 for c in cards if c["front"] and c["back"]) == 1


def test_card_rename_plan(tmp_path):
    for n in ("1.jpg", "2.jpg"):
        (tmp_path / n).write_text(n)
    cards = ai.group_cards({str(tmp_path / "1.jpg"): card("front"), str(tmp_path / "2.jpg"): card("back", name=None)})
    assert [new.rsplit("\\", 1)[-1].rsplit("/", 1)[-1] for _, new in ai.plan_card_rename(cards)] == [
        "Pikachu_25_678_front.jpg", "Pikachu_25_678_back.jpg"]


def test_front_lookup_refuses_ambiguous_matches(tmp_path):
    (tmp_path / "Mew_151_678_front.jpg").write_text("")
    back = str(tmp_path / "b.jpg")
    assert ai.find_front_in_folder(back, "12345678") == {"name": "Mew", "number": "151"}
    (tmp_path / "Pikachu_25_678_front.jpg").write_text("")
    assert ai.find_front_in_folder(back, "12345678") is None


# ---------------------------------------------------------------- impostazioni

@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DIR", str(tmp_path))
    monkeypatch.setattr(settings, "PATH", str(tmp_path / "settings.json"))
    monkeypatch.setattr(settings, "OLD_PATH", str(tmp_path / "PhotoSuite.json"))
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    return tmp_path / "settings.json"


@pytest.mark.skipif(not dpapi.AVAILABLE, reason="DPAPI esiste solo su Windows")
def test_key_is_encrypted_on_disk(store):
    settings.save({**settings.DEFAULTS, "api_key": "sk-segreta-è"})
    assert "segreta" not in store.read_text(encoding="utf-8")
    assert settings.load()["api_key"] == "sk-segreta-è"


def test_plain_key_from_version_1_0_is_still_read(store):
    store.write_text(json.dumps({"api_key": "sk-vecchia"}), encoding="utf-8")
    assert settings.load()["api_key"] == "sk-vecchia"


def test_settings_of_photo_suite_are_taken_over_and_left_alone(store, tmp_path):
    settings.save({**settings.DEFAULTS, "api_key": "sk-vecchia", "appearance": "light", "convert": {"quality": 71}})
    old = store.rename(tmp_path / "PhotoSuite.json")
    before = old.read_bytes()
    data = settings.load()
    assert (data["api_key"], data["appearance"], data["convert"]) == ("sk-vecchia", "light", {"quality": 71})
    settings.save(data | {"api_key": "sk-nuova"})
    assert settings.load()["api_key"] == "sk-nuova" and old.read_bytes() == before


def test_damaged_new_settings_do_not_bring_back_the_old_ones(store, tmp_path):
    (tmp_path / "PhotoSuite.json").write_text('{"appearance": "light"}', encoding="utf-8")
    store.write_text("{rotto", encoding="utf-8")
    loaded = settings.load()
    assert loaded == settings.DEFAULTS | {"unreadable": True}
    settings.save(loaded | {"appearance": "light"})
    assert (tmp_path / (store.name + ".bak")).read_text(encoding="utf-8") == "{rotto"
    assert settings.load() == settings.DEFAULTS | {"appearance": "light"}
    settings.save(settings.load())
    assert (tmp_path / (store.name + ".bak")).read_text(encoding="utf-8") == "{rotto"


def test_busy_settings_are_kept(store, monkeypatch):
    settings.save(settings.DEFAULTS | {"model": "mio/modello"})
    before = store.read_bytes()
    monkeypatch.setattr(settings.core, "read_text", lambda path: (_ for _ in ()).throw(PermissionError("occupato")))
    settings.save(settings.load())
    monkeypatch.undo()
    assert store.with_name(store.name + ".bak").read_bytes() == before


@pytest.mark.skipif(not settings.dpapi.AVAILABLE, reason="DPAPI solo su Windows")
def test_key_of_another_account_survives_until_replaced(store):
    store.write_text('{"api_key_protected": "AAAA"}', encoding="utf-8")
    loaded = settings.load()
    assert loaded["api_key"] == ""
    settings.save(loaded | {"appearance": "light"})
    assert json.loads(store.read_text(encoding="utf-8"))["api_key_protected"] == "AAAA"
    settings.save(settings.load() | {"api_key": "sk-nuova"})
    assert settings.load()["api_key"] == "sk-nuova"


def test_environment_key_is_not_written(store, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-env")
    settings.save(settings.load())
    assert "api_key_protected" not in json.loads(store.read_text(encoding="utf-8"))


@pytest.mark.parametrize("content", ["null", "[1]", "{rotto", '{"convert": null, "appearance": 5}',
                                     '{"api_key": null, "api_key_protected": "!!"}', '{"appearance": "blu"}'])
def test_damaged_settings_fall_back_to_defaults(store, content):
    store.write_text(content, encoding="utf-8")
    loaded = settings.load()
    assert {k: loaded[k] for k in settings.DEFAULTS} == settings.DEFAULTS


def test_merge_checks_types_and_choices():
    defaults = {"q": 90, "m": "a", "b": False}
    assert settings.merge({"q": True, "m": "z", "b": 1, "x": 3}, defaults, {"m": ("a", "c")}) == defaults
    assert settings.merge({"q": 50, "m": "c"}, defaults, {"m": ("a", "c")}) == {"q": 50, "m": "c", "b": False}
