"""Prove sulla finestra vera, tenuta nascosta. Si saltano dove non c'è uno schermo."""
import os
import threading
import time
import tkinter

import customtkinter
import pytest
from PIL import Image

from pixakeet import ai, core, i18n, recipes, recognize, settings, ui, ui_recognize


@pytest.fixture(scope="module")
def window(tmp_path_factory):
    patch = pytest.MonkeyPatch()
    folder = tmp_path_factory.mktemp("cfg")
    patch.setattr(settings, "DIR", str(folder))
    patch.setattr(settings, "PATH", str(folder / "settings.json"))
    patch.setattr(settings, "OLD_PATH", str(folder / "vecchie.json"))
    (folder / "settings.json").write_text('{"language": "it"}', encoding="utf-8")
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
    window.results.clear()
    window.digests.clear()
    window.memory.clear()
    window.cfg["recipes"].clear()
    window.undo_stack.clear()
    window.cfg["api_key"] = ""
    for key, value in (("out_format", "JPG"), ("resize_mode", "Nessuno"), ("max_kb", ""), ("crop", "Originale"), ("output", "Stessa cartella")):
        window.cv[key].set(value)
    window.cv["delete_original"].set(False)
    return window


def wait(app, condition, seconds=30):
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
    app.results.update({f: {"psa": {"serial": str(i)}} for i, f in enumerate(files)})
    app.rn["pattern"].set("img_{n}")
    app.rn["start"].set("2")
    app.run_rename()
    wait(app, lambda: not app.busy)
    assert [os.path.basename(f) for f in app.files] == ["img_2.jpg", "img_3.jpg", "img_4.jpg"]
    assert [app.results[f]["psa"]["serial"] for f in app.files] == ["0", "1", "2"]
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


@pytest.fixture
def psa(app, tmp_path, monkeypatch):
    """Due foto della stessa carta, con un nome letto male. Restituisce le chiamate fatte all'AI."""
    load(app, tmp_path, "1.jpg", "2.jpg")
    app.cfg["api_key"] = "k"
    app.rc["kind"].set(recognize.PSA.label)
    app._sync_recognize()
    calls = []

    def analyze(path, key, model, prompt, parse):
        calls.append(os.path.basename(path))
        back = os.path.basename(path) == "1.jpg"
        return {"side": "back" if back else "front", "name": None if back else "Mev", "number": "151", "serial": "12345678", "grade": "10"}
    monkeypatch.setattr(ai, "analyze", analyze)
    return calls


def test_ai_names_wait_for_a_confirmation(app, tmp_path, psa):
    app.run_recognize("rename")
    wait(app, lambda: app.review)
    review = app.review
    assert sorted(os.listdir(tmp_path)) == ["1.jpg", "2.jpg"]
    review.tree.selection_set(str(tmp_path / "1.jpg"))
    wait(app, lambda: review.current == str(tmp_path / "1.jpg"))
    review.vars["name"].set("Mew")
    review.confirm()
    wait(app, lambda: not app.busy)
    assert sorted(os.listdir(tmp_path)) == ["Mew_151_678_back.jpg", "Mew_151_678_front.jpg"]
    app.run_recognize("collage")
    wait(app, lambda: (tmp_path / "Mew_151_12345678.jpg").exists() and not app.busy)
    assert sorted(psa) == ["1.jpg", "2.jpg"]
    app.undo_rename()
    assert {"1.jpg", "2.jpg"} <= set(os.listdir(tmp_path))


def test_rewriting_the_serial_keeps_the_pair(app, tmp_path, psa):
    app.run_recognize("rename")
    wait(app, lambda: app.review)
    review = app.review
    review.tree.selection_set(str(tmp_path / "2.jpg"))
    wait(app, lambda: review.current == str(tmp_path / "2.jpg"))
    for text in ("1234", "", "9", "99999001"):
        review.vars["serial"].set(text)
        review.refresh()
    review.confirm()
    wait(app, lambda: not app.busy)
    assert sorted(os.listdir(tmp_path)) == ["Mev_151_001_back.jpg", "Mev_151_001_front.jpg"]


def test_closing_right_after_an_edit_is_quiet(app, tmp_path, psa, capfd):
    app.run_recognize("rename")
    wait(app, lambda: app.review and app.review.current)
    app.review.vars["name"].set("X")
    app.review.close()
    end = time.time() + 0.4
    wait(app, lambda: time.time() > end)
    assert "invalid command" not in capfd.readouterr().err


def test_another_photo_with_the_same_name_is_read_again(app, tmp_path, psa):
    app.run_recognize("analyze")
    wait(app, lambda: not app.busy)
    app.clear_files()
    Image.new("RGB", (90, 70), "green").save(tmp_path / "2.jpg")
    app.add_paths([str(tmp_path)])
    wait(app, lambda: len(app.info) == 2)
    app.run_recognize("analyze")
    wait(app, lambda: not app.busy)
    assert sorted(psa) == ["1.jpg", "2.jpg", "2.jpg"]


def test_huge_photos_use_fewer_workers(app):
    app.info.update({"a": {"size": (100, 100)}, "b": {"size": (12000, 9000)}})
    assert app._workers(["a"]) == ui.WORKERS and app._workers(["a", "b", "c"]) == 2


def test_cancelled_review_changes_nothing(app, tmp_path, psa):
    app.run_recognize("rename")
    wait(app, lambda: app.review)
    app.review.close()
    assert app.review is None and sorted(os.listdir(tmp_path)) == ["1.jpg", "2.jpg"]


def test_corrections_are_remembered_after_a_restart(app, tmp_path, psa):
    app.run_recognize("rename")
    wait(app, lambda: app.review)
    app.review.tree.selection_set(str(tmp_path / "2.jpg"))
    wait(app, lambda: app.review.current == str(tmp_path / "2.jpg"))
    app.review.vars["name"].set("Mew")
    app.review.confirm(rename=False)
    assert sorted(os.listdir(tmp_path)) == ["1.jpg", "2.jpg"]
    app.results.clear()
    app.memory = recognize.Memory(app.memory.path)
    app.cfg["api_key"] = ""
    app.run_recognize("analyze")
    wait(app, lambda: not app.busy)
    assert app.results[str(tmp_path / "2.jpg")]["psa"]["name"] == "Mew" and len(psa) == 2


def test_excluded_file_is_not_renamed(app, tmp_path, psa):
    app.run_recognize("rename")
    wait(app, lambda: app.review)
    app.review.tree.selection_set(str(tmp_path / "1.jpg"))
    wait(app, lambda: app.review.current == str(tmp_path / "1.jpg"))
    app.review.include.set(False)
    app.review._toggle_skip()
    app.review.confirm()
    wait(app, lambda: not app.busy)
    assert sorted(os.listdir(tmp_path)) == ["1.jpg", "Mev_151_678_front.jpg"]


def test_custom_kind_needs_its_fields(app, tmp_path):
    load(app, tmp_path, "a.jpg")
    app.rc["kind"].set(recognize.CUSTOM_LABEL)
    app._sync_recognize()
    app.run_recognize("rename")
    assert status(app).startswith("✕") and not app.busy
    app.rc["kind"].set(recognize.RECEIPT.label)
    app._sync_recognize()
    assert app.rc["pattern"].get() == recognize.RECEIPT.pattern


def test_stop_keeps_what_is_done_and_the_next_run_works(app, tmp_path, monkeypatch):
    load(app, tmp_path, *[f"{i:02}.png" for i in range(12)])
    started, go = threading.Event(), threading.Event()
    real = core.convert_image
    monkeypatch.setattr(core, "convert_image", lambda p, o: (started.set(), go.wait(10), real(p, o))[2])
    app.run_convert()
    wait(app, lambda: started.is_set() and app.stop_btn.winfo_manager())
    app._stop()
    go.set()
    wait(app, lambda: not app.busy)
    done = [n for n in os.listdir(tmp_path) if n.endswith(".jpg")]
    assert 0 < len(done) <= ui.WORKERS and f"Fermato: {12 - len(done)}" in status(app)
    assert not app.stop_btn.winfo_manager()
    app.run_convert()
    wait(app, lambda: not app.busy)
    assert "Fermato" not in status(app)


def test_pdf(app, tmp_path, monkeypatch):
    load(app, tmp_path, "a.jpg", "b.jpg")
    monkeypatch.setattr(ui.filedialog, "asksaveasfilename", lambda **k: str(tmp_path / "x.pdf"))
    app.cl["mode"].set("PDF")
    app._sync_collage()
    app.run_collage()
    wait(app, lambda: not app.busy)
    app.cl["mode"].set("Unico collage")
    app._sync_collage()
    assert (tmp_path / "x.pdf").read_bytes().startswith(b"%PDF") and "2 pagine" in status(app)


def test_stopped_pdf_leaves_no_file(app, tmp_path, monkeypatch):
    load(app, tmp_path, "a.jpg", "b.jpg")
    monkeypatch.setattr(ui.filedialog, "asksaveasfilename", lambda **k: str(tmp_path / "x.pdf"))
    real = core.build_pdf
    monkeypatch.setattr(core, "build_pdf", lambda *a: (app.cancelled.wait(10), real(*a))[1])
    app.run_pdf()
    app._stop()
    wait(app, lambda: not app.busy)
    assert not (tmp_path / "x.pdf").exists() and "nessun PDF" in status(app)


def test_personal_recipe_round_trip(app, monkeypatch):
    monkeypatch.setattr(ui.ctk, "CTkInputDialog", lambda **k: type("D", (), {"get_input": lambda self: " Per il blog "})())
    app.cv["crop"].set("16:9")
    app.cv["watermark"].set("© io")
    app._save_recipe()
    assert settings.load()["recipes"]["Per il blog"]["crop"] == "16:9"
    app._apply_recipe("Annuncio", recipes.builtin("Annuncio"))
    assert app.cv["crop"].get() == "Originale" and app.cv["watermark"].get() == "© io"
    app.cv["watermark"].set("")
    app._apply_recipe("Per il blog", app.cfg["recipes"]["Per il blog"])
    assert app.cv["crop"].get() == "16:9" and app.cv["watermark"].get() == "© io"
    app.cv["watermark"].set("")
    app._remove_recipe("Per il blog")
    assert settings.load()["recipes"] == {}


def test_png_ignores_the_weight_field(app, tmp_path):
    load(app, tmp_path, "a.jpg")
    app.cv["out_format"].set("PNG")
    app.cv["max_kb"].set("500")
    assert app._convert_options().max_kb == app.cfg["convert"]["max_kb"] == 500
    app.cv["max_kb"].set("abc")
    app._sync_convert()
    assert app.weight_entry.cget("state") == "disabled"
    app.run_convert()
    wait(app, lambda: not app.busy)
    assert (tmp_path / "a.png").exists()


def test_strip_overwrite(app, tmp_path):
    files = load(app, tmp_path, "a.jpg")
    app.mt["dest"].set("Sovrascrivi")
    app.run_strip()
    wait(app, lambda: not app.busy)
    app.mt["dest"].set("Copia _clean")
    assert app.files == files and os.listdir(tmp_path) == ["a.jpg"]


def texts(widget):
    """Tutto ciò che si legge in una finestra: etichette, pulsanti, scelte e intestazioni."""
    found = []
    for option in ("text", "values"):
        try:
            value = widget.cget(option)
        except (ValueError, AttributeError, tkinter.TclError):
            continue
        found += [value] if isinstance(value, str) else list(value)
    if isinstance(widget, tkinter.ttk.Treeview):
        found += [widget.heading(c, "text") for c in ("#0", *widget["columns"])]
    for child in widget.winfo_children():
        found += texts(child)
    return [t for t in found if t.strip()]


@pytest.fixture
def english(app):
    app._set_language("English")
    yield app
    if app.review:
        app.review.close()
    app._set_language("Italiano")


def test_no_italian_is_left_in_english(english, tmp_path, psa):
    app = english
    italian = {t for t in i18n.EN if i18n.tr(t) != t} | {t.upper() for t in i18n.EN if i18n.tr(t).upper() != t.upper()}
    app.add_paths([str(tmp_path)])
    wait(app, lambda: len(app.info) == 2)
    app.run_recognize("rename")
    wait(app, lambda: app.review and app.review.current)
    seen = texts(app)
    assert "Prepare 2 files" in seen and "Check the names" in seen and "Remove GPS" in seen
    assert not italian & set(seen)


def test_changing_language_keeps_files_options_and_saved_values(app, tmp_path):
    paths = load(app, tmp_path, "a.jpg", "b.jpg")
    app.tree.selection_set(paths[1])
    app.cv["resize_mode"].set("Lato lungo")
    app.cv["suffix"].set("_x")
    app.rn["pattern"].set("{data}_{nome}")
    app.show_page("settings")
    app._set_language("English")
    try:
        assert app.files == paths and app.tree.selection() == (paths[1],) and app.current_page == "settings"
        assert app.rn["pattern"].get() == "{date}_{name}"
        assert app._convert_options().resize_mode == app.cfg["convert"]["resize_mode"] == "Lato lungo"
        assert settings.load()["language"] == "en"
    finally:
        app._set_language("Italiano")
        app.cv["suffix"].set("")
    assert app.rn["pattern"].get() == "{data}_{nome}"
    app.rn["pattern"].set("{nome}")


def test_choosing_a_translated_option_stores_the_internal_value(english):
    button = english.crop_seg
    english.cv["crop"].set("1:1")
    english._sync_convert()
    button._command("Add borders")
    assert english.cv["crop_mode"].get() == "Aggiungi bordi" and button.get() == "Add borders"
    english.cv["crop_mode"].set("Ritaglia")
    assert button.get() == "Crop"


def test_language_does_not_change_while_busy(app):
    app.busy = True
    app.language_choice.set("English")
    app._set_language("English")
    app.busy = False
    assert i18n.language() == "it" and app.language_choice.get() == "Italiano"


def test_rebuilding_leaves_no_timers_of_destroyed_widgets(app):
    def orphans():
        scripts = [app.tk.splitlist(app.tk.call("after", "info", t))[0] for t in app.tk.splitlist(app.tk.call("after", "info"))]
        return [c for c in scripts if not app.tk.call("info", "commands", str(c).split()[0])]

    app.update()
    before = set(orphans())
    for name in ("English", "Italiano"):
        app._set_language(name)
        assert not set(orphans()) - before
        app.update()


def test_hidden_controls_stay_hidden_when_the_scale_changes(app):


    def shown():
        app.update()
        frames = {name: frame for name, (_, frame) in app.pages.items()}
        named = frames | {"stop": app.stop_btn, "open": app.open_btn, "pdf": app.pdf_page, "custom": app.rc_custom}
        return {name for name, widget in named.items() if widget.winfo_manager()}

    app.show_page("convert")
    app.rc["kind"].set(recognize.PSA.label)
    app._sync_recognize()
    before = shown()
    row = app.tree.column("#0", "width"), tkinter.ttk.Style(app).lookup("Suite.Treeview", "rowheight")
    try:
        customtkinter.set_widget_scaling(1.5)
        end = time.time() + .2
        wait(app, lambda: time.time() > end)
        assert shown() == before == {"convert"}
        assert tkinter.ttk.Style(app).lookup("Suite.Treeview", "rowheight") > row[1]
    finally:
        customtkinter.set_widget_scaling(1)
        end = time.time() + .2
        wait(app, lambda: time.time() > end)


@pytest.mark.parametrize("language", ["English", "Italiano"])
def test_toolbar_fits_the_smallest_window(app, language):
    app._set_language(language)
    try:
        app.update()
        tools = app.queue_side.winfo_children()[1]
        assert tools.winfo_reqwidth() <= (1120 - 228 - 400 - 30) * customtkinter.ScalingTracker.get_widget_scaling(app)
    finally:
        app._set_language("Italiano")


def test_second_click_does_not_open_another_review(app, tmp_path, psa):
    app.run_recognize("rename")
    wait(app, lambda: app.review)
    first = app.review
    app.run_recognize("rename")
    app.update()
    assert app.review is first
    first.close()


def test_typing_a_serial_never_touches_another_card(app, tmp_path, psa, monkeypatch):
    monkeypatch.setattr(ai, "analyze", lambda path, *a: {
        "side": "front" if path.endswith("1.jpg") else "back", "name": "Pikachu" if path.endswith("1.jpg") else "Mew",
        "number": "1", "serial": "1234567" if path.endswith("1.jpg") else None, "grade": None})
    app.run_recognize("rename")
    wait(app, lambda: app.review and app.review.current)
    review, one, two = app.review, str(tmp_path / "1.jpg"), str(tmp_path / "2.jpg")
    review.tree.selection_set(two)
    wait(app, lambda: review.current == two)
    for text in ("123456", "1234567", "12345678"):
        review.vars["serial"].set(text)
        review.refresh()
    assert review.results[one]["serial"] == "1234567" and review.results[two]["serial"] == "12345678"
    review.close()


def test_two_photos_joined_by_mistake_can_be_separated(app, tmp_path, psa):
    app.run_recognize("rename")
    wait(app, lambda: app.review and app.review.current)
    review, other = app.review, str(tmp_path / "2.jpg")
    review.together.set(False)
    review.vars["serial"].set("99999999")
    review.refresh()
    assert review.results[other]["serial"] == "12345678" and review.results[review.current]["serial"] == "99999999"
    review.close()


def test_pattern_is_the_one_chosen_at_the_start(app, tmp_path, psa, monkeypatch):
    go = threading.Event()
    data = {"titolo": "Vaso", "marca": None, "colore": None, "misura": None}
    monkeypatch.setattr(ai, "analyze", lambda *a: (go.wait(10), data)[1])
    app.rc["kind"].set(recognize.ITEM.label)
    app._sync_recognize()
    app.run_recognize("rename")
    app.rc["kind"].set(recognize.RECEIPT.label)
    app._sync_recognize()
    go.set()
    wait(app, lambda: app.review)
    assert app.review.pattern == recognize.ITEM.pattern and len(app.review.plan) == 2
    app.review.close()


def test_file_removed_while_reading_is_left_alone(app, tmp_path, psa, monkeypatch):
    go, real = threading.Event(), ai.analyze
    monkeypatch.setattr(ai, "analyze", lambda *a: (go.wait(10), real(*a))[1])
    app.run_recognize("rename")
    app.tree.selection_set(str(tmp_path / "1.jpg"))
    app.remove_selected()
    go.set()
    wait(app, lambda: app.review)
    assert list(app.review.results) == list(app.results) == [str(tmp_path / "2.jpg")]
    app.review.close()


def test_failed_saving_of_readings_is_reported(app, tmp_path, psa, monkeypatch):
    shown = []
    monkeypatch.setattr(ui.messagebox, "showwarning", lambda _, text: shown.append(text))
    with monkeypatch.context() as m:
        m.setattr(app.memory, "save", lambda: (_ for _ in ()).throw(OSError("disco pieno")))
        app.run_recognize("analyze")
        wait(app, lambda: not app.busy)
    assert "disco pieno" in shown[0] and "1 avvisi" in status(app)


def test_corrections_survive_a_rewritten_file(app, tmp_path, psa):
    app.run_recognize("analyze")
    wait(app, lambda: not app.busy)
    path = str(tmp_path / "1.jpg")
    Image.new("RGB", (80, 80), "blue").save(path)
    app._replace_paths({path: path}, reload=True)
    wait(app, lambda: path in app.digests)
    assert recognize.Memory(app.memory.path).get(recognize.digest(path), recognize.PSA)["number"] == "151"


def test_open_pages_follow_the_list(app, tmp_path):
    app.show_page("rename")
    paths = load(app, tmp_path, "a.jpg", "b.jpg")
    wait(app, lambda: "a.jpg" in app.rename_preview.get("1.0", "end"))
    app.show_page("meta")
    app.tree.selection_set(paths[0])
    app.remove_selected()
    wait(app, lambda: "b.jpg" in app.meta_box.get("1.0", "end"))
    app.clear_files()
    wait(app, lambda: "Seleziona un file" in app.meta_box.get("1.0", "end"))


def test_unreadable_photo_never_shows_the_previous_one(app, tmp_path, psa):
    app.run_recognize("rename")
    wait(app, lambda: app.review and getattr(app.review, "_image", None))
    review = app.review
    os.remove(tmp_path / "2.jpg")
    review.tree.selection_set(str(tmp_path / "2.jpg"))
    wait(app, lambda: review.photo.cget("text") == "Foto non leggibile")
    assert review.photo.cget("image") is app._blank
    review.close()


def test_keyboard_reaches_every_page(app):
    assert all(app.bind(f"<Control-Key-{number}>") for number in range(1, len(app.pages) + 1))
    app.show_page("rename")
    app._main_action()
    assert "Aggiungi dei file" in status(app)


def test_review_of_many_cards_is_quick(app, tmp_path):
    results = {str(tmp_path / f"{i}.jpg"): {"side": ("front", "back")[i % 2], "name": "N", "number": "1",
                                            "serial": f"{i // 2:08}", "grade": None} for i in range(1000)}
    start = time.time()
    review = ui_recognize.ReviewWindow(app, recognize.PSA, results, "", lambda *a: None)
    assert time.time() - start < 5
    start = time.time()
    review.refresh()
    assert time.time() - start < 1.5
    review.close()


def test_preview_text_fits_at_the_minimum_size(window, tmp_path):
    folder = tmp_path / ("cartella_con_un_nome_molto_lungo" * 3)
    folder.mkdir()
    Image.new("RGB", (400, 300)).save(folder / "a.jpg")
    window.add_paths([str(folder)])
    wait(window, lambda: window.info and window.tree.get_children())
    window.tree.selection_set(window.files[0])
    wait(window, lambda: "MP" in window.preview_info.cget("text"))
    width = 462  # il riquadro con la finestra alla misura minima; nei test è nascosta e non ha misure proprie
    window._wrap_preview_info(width)
    window.update_idletasks()
    assert window.preview_info.winfo_reqwidth() <= width - 240 - 28 - 12


def test_language_selector_follows_the_language(window):
    window._set_language("English")
    assert window.language_choice.get() == "English"
    window._set_language("Italiano")
    assert window.language_choice.get() == "Italiano"


def test_missing_key_is_reported_once(app, tmp_path, monkeypatch):
    load(app, tmp_path, "a.jpg", "b.jpg", "c.jpg")
    app.memory.clear()
    with open(app.memory.path, "w") as f:
        f.write("{}")  # esistono già letture: l'avviso iniziale non compare
    monkeypatch.setitem(app.cfg, "api_key", "")
    seen = []
    monkeypatch.setattr(app, "_finish", lambda message, errors=(): seen.append(list(errors)))
    app.run_recognize("analyze")
    wait(app, lambda: seen)
    assert len(seen[0]) == 1 and "3 foto non lette" in seen[0][0]


def test_licenses_open_a_file_that_exists(app, monkeypatch):
    opened = []
    monkeypatch.setattr(os, "startfile", opened.append)
    app._open_licenses()
    assert len(opened) == 1
    with open(opened[0], encoding="utf-8") as f:
        assert "libde265" in f.read()
