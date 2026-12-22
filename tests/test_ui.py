"""Prove sulla finestra vera, tenuta nascosta. Si saltano dove non c'è uno schermo."""
import os
import time
import tkinter

import pytest
from PIL import Image

from photo_suite import ai, settings, ui


@pytest.fixture(scope="module")
def window(tmp_path_factory):
    patch = pytest.MonkeyPatch()
    folder = tmp_path_factory.mktemp("cfg")
    patch.setattr(settings, "DIR", str(folder))
    patch.setattr(settings, "PATH", str(folder / "settings.json"))
    patch.delenv("OPENROUTER_API_KEY", raising=False)
    try:
        app = ui.App()
    except tkinter.TclError as e:
        patch.undo()
        pytest.skip(f"nessuno schermo: {e}")
    app.withdraw()
    yield app
    app._on_close()
    patch.undo()


@pytest.fixture
def app(window, monkeypatch):
    monkeypatch.setattr(ui.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(ui.messagebox, "showwarning", lambda *a, **k: None)
    monkeypatch.setattr(ui.messagebox, "showerror", lambda *a, **k: None)
    window.clear_files()
    window.psa_results.clear()
    window.undo_stack.clear()
    window.cfg["api_key"] = ""
    for key, value in (("out_format", "JPG"), ("resize_mode", "Nessuno"), ("max_kb", ""), ("output", "Stessa cartella")):
        window.cv[key].set(value)
    window.cv["delete_original"].set(False)
    return window


def wait(app, condition, seconds=10):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        if condition():
            return
        time.sleep(0.01)
    raise AssertionError(f"tempo scaduto; stato: {app.status.cget('text')}")


def load(app, folder, *names):
    for i, name in enumerate(names):
        Image.new("RGB", (60 + i, 40), "red").save(folder / name)
    app.add_paths([str(folder)])
    wait(app, lambda: len(app.files) == len(names) and len(app.info) == len(names))
    return [str(folder / n) for n in names]


def status(app):
    return app.status.cget("text")


def test_every_page_opens(app):
    for page in app.pages:
        app.show_page(page)
        app.update()


def test_background_error_does_not_freeze_the_window(app, tmp_path):
    broken = tmp_path / "rotta.jpg"
    broken.write_bytes(b"non sono una foto")
    app.add_paths([str(broken)])
    wait(app, lambda: app.info.get(str(broken), {}).get("format") == "ERR")
    app.tree.selection_set(str(broken))
    wait(app, lambda: status(app).startswith("✕"))
    app.events.put(("call", lambda: app._set_status("vivo")))
    wait(app, lambda: status(app) == "vivo")


def test_failing_event_does_not_stop_the_pump(app):
    app.events.put(("call", lambda: 1 / 0))
    app.events.put(("call", lambda: app._set_status("vivo")))
    wait(app, lambda: status(app) == "vivo")


def test_convert_keeps_originals(app, tmp_path):
    files = load(app, tmp_path, "a.jpg", "b.png")
    before = [open(f, "rb").read() for f in files]
    app.run_convert()
    wait(app, lambda: not app.busy)
    assert [open(f, "rb").read() for f in files] == before
    assert sorted(os.listdir(tmp_path)) == ["a.jpg", "a_1.jpg", "b.jpg", "b.png"]
    assert status(app).startswith("✓ 2 file")


def test_convert_with_delete_updates_the_list(app, tmp_path):
    load(app, tmp_path, "a.jpg", "b.png")
    app.cv["delete_original"].set(True)
    app.run_convert()
    wait(app, lambda: not app.busy)
    assert app.files == [str(tmp_path / "a.jpg"), str(tmp_path / "b.jpg")]
    assert sorted(os.listdir(tmp_path)) == ["a.jpg", "b.jpg"]


def test_invalid_number_stops_the_conversion(app, tmp_path):
    load(app, tmp_path, "a.jpg")
    app.cv["resize_mode"].set("Lato lungo")
    app.cv["resize_value"].set("12x")
    app.run_convert()
    assert not app.busy and "Dimensioni" in status(app)
    app.cv["resize_value"].set("1920")


def test_shifting_rename_keeps_all_rows_and_undoes(app, tmp_path):
    files = load(app, tmp_path, "img_1.jpg", "img_2.jpg", "img_3.jpg")
    app.psa_results.update({f: {"serial": str(i)} for i, f in enumerate(files)})
    app.rn["pattern"].set("img_{n}")
    app.rn["start"].set("2")
    app.run_rename()
    wait(app, lambda: not app.busy)
    assert [os.path.basename(f) for f in app.files] == ["img_2.jpg", "img_3.jpg", "img_4.jpg"]
    assert [app.psa_results[f]["serial"] for f in app.files] == ["0", "1", "2"]
    assert list(app.tree.get_children()) == app.files
    app.undo_rename()
    assert app.files == files and sorted(os.listdir(tmp_path)) == ["img_1.jpg", "img_2.jpg", "img_3.jpg"]
    app.rn["pattern"].set("{nome}")
    app.rn["start"].set("1")


def test_rename_waits_for_a_running_batch(app, tmp_path):
    load(app, tmp_path, "a.jpg")
    app.rn["pattern"].set("nuovo")
    app.busy = True
    try:
        app.run_rename()
    finally:
        app.busy = False
        app.rn["pattern"].set("{nome}")
    assert os.listdir(tmp_path) == ["a.jpg"]


def test_rename_and_undo_while_thumbnails_load(app, tmp_path):
    names = [f"foto_{i:02}.png" for i in range(30)]
    for n in names:
        Image.effect_noise((900, 700), 60).save(tmp_path / n, compress_level=0)
    app.add_paths([str(tmp_path)])
    wait(app, lambda: len(app.files) == 30)
    app.rn["pattern"].set("nuova_{n:02}")
    app.run_rename()
    wait(app, lambda: not app.busy)
    app.rn["pattern"].set("{nome}")
    assert all(n.startswith("nuova_") for n in os.listdir(tmp_path)), status(app)
    app.undo_rename()
    assert sorted(os.listdir(tmp_path)) == names, status(app)


def test_metadata_page_shows_the_selected_file(app, tmp_path):
    load(app, tmp_path, "a.jpg")
    app.show_page("meta")
    wait(app, lambda: "a.jpg" in app.meta_box.get("1.0", "end"))


def test_same_file_is_added_once_whatever_the_case(app, tmp_path):
    files = load(app, tmp_path, "a.jpg")
    app.add_paths([files[0].upper()])
    wait(app, lambda: "Nessuna nuova" in status(app))
    assert app.files == files


def test_remove_button_works_while_typing(app, tmp_path, monkeypatch):
    files = load(app, tmp_path, "a.jpg", "b.jpg")
    monkeypatch.setattr(app, "_typing", lambda: True)
    app.tree.selection_set(files[0])
    app._on_delete_key()
    assert app.files == files
    app.remove_selected()
    assert app.files == files[1:]


def test_pairs_mode_with_two_files_does_not_ask_where_to_save(app, tmp_path):
    load(app, tmp_path, "a.jpg", "b.jpg", "c.jpg")
    app.cl["mode"].set("A coppie")
    app.run_collage()
    wait(app, lambda: not app.busy)
    app.cl["mode"].set("Unico collage")
    assert (tmp_path / "a_collage.jpg").exists()
    assert "senza coppia" in status(app)


def test_psa_flow(app, tmp_path, monkeypatch):
    load(app, tmp_path, "1.jpg", "2.jpg")
    app.cfg["api_key"] = "k"
    sides = {"1.jpg": "back", "2.jpg": "front"}
    monkeypatch.setattr(ai, "analyze_card", lambda p, k, m: {
        "side": sides[os.path.basename(p)], "name": "Mew" if sides[os.path.basename(p)] == "front" else None,
        "number": "151", "serial": "12345678", "grade": "10"})
    app.run_psa("rename")
    wait(app, lambda: not app.busy)
    assert sorted(os.listdir(tmp_path)) == ["Mew_151_678_back.jpg", "Mew_151_678_front.jpg"]
    app.run_psa("collage")
    wait(app, lambda: (tmp_path / "Mew_151_12345678.jpg").exists() and not app.busy)


def test_strip_overwrite(app, tmp_path):
    files = load(app, tmp_path, "a.jpg")
    app.mt["dest"].set("Sovrascrivi")
    app.run_strip()
    wait(app, lambda: not app.busy)
    app.mt["dest"].set("Copia _clean")
    assert app.files == files and os.listdir(tmp_path) == ["a.jpg"]
