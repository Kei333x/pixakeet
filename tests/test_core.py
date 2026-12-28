import contextlib
import glob
import os
import re
import sys
import threading
import uuid

import pytest
from PIL import Image, ImageCms, PngImagePlugin

from pixakeet import core, trash
from pixakeet.core import ConvertOptions

GPS = {1: "N", 2: (45.0, 1.0, 2.0), 3: "E", 4: (9.0, 1.0, 2.0)}


def make_exif(orientation=6):
    exif = Image.Exif()
    exif[core.ORIENTATION] = orientation
    exif[271] = "MarcaProva"
    exif.get_ifd(core.GPS_IFD).update(GPS)
    return exif.tobytes()


def make(path, fmt="JPEG", size=(80, 40), color="red", mode="RGB", **params):
    Image.new(mode, size, color).save(path, fmt, **params)
    return str(path)


def pixels(path):
    with Image.open(path) as img:
        return img.convert("RGBA").tobytes()


def exif_of(path):
    with Image.open(path) as img:
        exif = img.getexif()
        return dict(exif), dict(exif.get_ifd(core.GPS_IFD))


# ---------------------------------------------------------------- conversione

def test_converting_to_same_format_keeps_the_original(tmp_path):
    src = make(tmp_path / "a.jpg")
    before = open(src, "rb").read()
    out, *_ = core.convert_image(src, ConvertOptions(quality=50))
    assert out != src
    assert open(src, "rb").read() == before


def test_delete_original_replaces_in_place(tmp_path):
    src = make(tmp_path / "a.jpg", size=(400, 200))
    out, *_ = core.convert_image(src, ConvertOptions(delete_original=True, resize_mode="Lato lungo", resize_value=100))
    assert out == src
    assert os.listdir(tmp_path) == ["a.jpg"]
    assert core.image_info(src)["size"] == (100, 50)


def test_delete_original_sends_it_to_the_trash(tmp_path, fake_trash):
    same, other = make(tmp_path / "a.jpg"), make(tmp_path / "b.png", "PNG")
    for src in (same, other):
        assert core.convert_image(src, ConvertOptions(delete_original=True)).note == ""
    assert fake_trash == [same, other]
    assert sorted(os.listdir(tmp_path)) == ["a.jpg", "b.jpg"]


def test_without_a_trash_the_original_stays(tmp_path, monkeypatch):
    src = make(tmp_path / "a.jpg")
    before = open(src, "rb").read()
    monkeypatch.setattr(trash, "send", lambda p: (_ for _ in ()).throw(trash.TrashError("questa unità non ha il Cestino")))
    result = core.convert_image(src, ConvertOptions(delete_original=True))
    assert "Cestino" in result.note and result.path == str(tmp_path / "a_1.jpg")
    assert open(src, "rb").read() == before


@pytest.mark.real_trash
@pytest.mark.skipif(sys.platform != "win32", reason="il Cestino esiste solo su Windows")
def test_real_trash_keeps_the_file_recoverable(tmp_path):
    src = str(tmp_path / f"prova_{uuid.uuid4().hex} è.jpg")
    make(src)
    if trash.why_unavailable(src):
        pytest.skip(trash.why_unavailable(src))
    data = open(src, "rb").read()
    with open(src, "rb"), pytest.raises(trash.TrashError):
        trash.send(src)
    assert os.path.exists(src)
    trash.send(src)
    assert not os.path.exists(src)
    found = []
    for record in glob.glob(os.path.splitdrive(src)[0] + "/$Recycle.Bin/*/$I*.jpg"):
        with contextlib.suppress(OSError):
            if os.path.basename(src).encode("utf-16-le") in open(record, "rb").read():
                found.append(record)
    assert len(found) == 1
    content = os.path.join(os.path.dirname(found[0]), "$R" + os.path.basename(found[0])[2:])
    assert open(content, "rb").read() == data
    os.remove(content)
    os.remove(found[0])


def test_trash_refuses_a_network_drive():
    if sys.platform == "win32":
        assert trash.why_unavailable(r"\\localhost\nessuna\a.jpg")


@pytest.mark.parametrize("mode", ["Lato lungo", "Larghezza", "Altezza"])
def test_pixel_sizes_never_enlarge(tmp_path, mode):
    out = core.convert_image(make(tmp_path / "a.jpg"), ConvertOptions(resize_mode=mode, resize_value=1080)).path
    assert core.image_info(out)["size"] == (80, 40)


@pytest.mark.parametrize("fmt", ["JPG", "PNG"])
@pytest.mark.parametrize("mode", ["RGB", "RGBA", "L", "LA", "P", "1", "CMYK", "I;16"])
@pytest.mark.parametrize("how", core.CROP_MODES)
def test_crop_gives_the_exact_ratio(tmp_path, fmt, mode, how):
    src = str(tmp_path / "in.tif")
    Image.new(mode, (301, 200), 0).save(src, "TIFF")
    for name, ratio in core.CROPS.items():
        out = core.convert_image(src, ConvertOptions(out_format=fmt, crop=name, crop_mode=how)).path
        w, h = core.image_info(out)["size"]
        assert abs(w - h * ratio) <= 1 or abs(h - w / ratio) <= 1 if ratio else (w, h) == (301, 200)


def test_crop_follows_the_visible_orientation_and_keeps_the_centre(tmp_path):
    img = Image.new("RGB", (400, 200), "red")
    img.paste("blue", (150, 50, 250, 150))
    img.save(tmp_path / "a.png", exif=make_exif())
    cut = core.convert_image(str(tmp_path / "a.png"), ConvertOptions(out_format="PNG", crop="1:1")).path
    padded = core.convert_image(str(tmp_path / "a.png"), ConvertOptions(out_format="PNG", crop="1:1", crop_mode="Aggiungi bordi")).path
    with Image.open(cut) as a, Image.open(padded) as b:
        assert a.size == (200, 200) and b.size == (400, 400)
        assert a.getpixel((100, 100)) == b.getpixel((200, 200)) == (0, 0, 255)
        assert b.getpixel((5, 200)) == (255, 255, 255)


def test_parallel_conversions_never_share_an_output(tmp_path):
    names = [make(tmp_path / f"a{ext}", fmt) for ext, fmt in
             ((".png", "PNG"), (".webp", "WEBP"), (".bmp", "BMP"), (".tif", "TIFF"))]
    barrier, outs = threading.Barrier(len(names)), []

    def run(src):
        barrier.wait()
        outs.append(core.convert_image(src, ConvertOptions())[0])
    threads = [threading.Thread(target=run, args=(n,)) for n in names]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(set(outs)) == len(names)


def test_write_new_reserves_distinct_names(tmp_path):
    target = str(tmp_path / "x.jpg")
    outs = []
    threads = [threading.Thread(target=lambda i=i: outs.append((core.write_new(target, bytes([i])), i)))
               for i in range(16)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len({p for p, _ in outs}) == 16
    assert all(open(p, "rb").read() == bytes([i]) for p, i in outs)


@pytest.mark.parametrize("fmt", ["JPG", "PNG", "WEBP", "AVIF"])
@pytest.mark.parametrize("mode", ["RGB", "RGBA", "L", "LA", "P", "1", "CMYK", "I;16"])
def test_every_mode_converts_with_all_edits(tmp_path, fmt, mode):
    src = str(tmp_path / "in.tif")
    Image.new(mode, (300, 200), 0).save(src, "TIFF")
    out, *_ = core.convert_image(src, ConvertOptions(out_format=fmt, watermark="© x", resize_mode="Lato lungo",
                                                     resize_value=120))
    assert core.image_info(out)["size"] == (120, 80)


def test_16_bit_gray_is_scaled_not_clipped(tmp_path):
    src = str(tmp_path / "g.png")
    Image.new("I;16", (50, 50), 30000).save(src)
    out, *_ = core.convert_image(src, ConvertOptions())
    with Image.open(out) as img:
        assert abs(img.convert("L").getpixel((5, 5)) - 117) <= 2


def test_cmyk_output_drops_the_source_profile(tmp_path):
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    src = make(tmp_path / "c.jpg", mode="CMYK", color=(0, 200, 200, 0), icc_profile=profile)
    out, *_ = core.convert_image(src, ConvertOptions(out_format="PNG"))
    with Image.open(out) as img:
        assert img.mode == "RGB"
        assert "icc_profile" not in img.info


def test_rgb_profile_is_kept(tmp_path):
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    out, *_ = core.convert_image(make(tmp_path / "c.jpg", icc_profile=profile), ConvertOptions(out_format="WEBP"))
    with Image.open(out) as img:
        assert img.info["icc_profile"] == profile


def test_animated_original_is_never_lost(tmp_path):
    src = str(tmp_path / "a.gif")
    frames = [Image.new("RGB", (20, 20), c) for c in ("red", "green", "blue")]
    frames[0].save(src, save_all=True, append_images=frames[1:])
    for opts in (ConvertOptions(out_format="Originale"), ConvertOptions(delete_original=True)):
        with pytest.raises(ValueError, match="fotogrammi"):
            core.convert_image(src, opts)
    assert os.listdir(tmp_path) == ["a.gif"]


def test_max_weight_is_respected(tmp_path):
    src = str(tmp_path / "n.png")
    Image.effect_noise((900, 700), 90).convert("RGB").save(src)
    for fmt in ("JPG", "WEBP"):
        result = core.convert_image(src, ConvertOptions(out_format=fmt, max_kb=60))
        assert result.after == os.path.getsize(result.path) <= 60 * 1024 and not result.warning


def test_low_quality_with_unreachable_limit_does_not_crash(tmp_path):
    src = str(tmp_path / "n.png")
    Image.effect_noise((190, 190), 90).convert("RGB").save(src)
    core.convert_image(src, ConvertOptions(quality=10, max_kb=1))


def test_oversized_resize_is_refused(tmp_path):
    with pytest.raises(ValueError, match="troppo grandi"):
        core.convert_image(make(tmp_path / "a.jpg"), ConvertOptions(resize_mode="Percentuale", resize_value=900_000))


def test_suffix_cannot_leave_the_output_folder(tmp_path):
    inner = tmp_path / "in"
    inner.mkdir()
    out, *_ = core.convert_image(make(inner / "a.jpg"), ConvertOptions(suffix="/../../evil"))
    assert os.path.dirname(out) == str(inner)


def test_relative_path(tmp_path, monkeypatch):
    make(tmp_path / "a.png", "PNG")
    monkeypatch.chdir(tmp_path)
    core.convert_image("a.png", ConvertOptions())
    assert (tmp_path / "a.jpg").exists()


def test_disguised_postscript_is_rejected(tmp_path):
    fake = tmp_path / "x.jpg"
    fake.write_bytes(b"%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 10 10\n%%EndComments\nshowpage\n")
    with pytest.raises(OSError):
        core.image_info(str(fake))


@pytest.mark.parametrize("fmt", list(core.OUTPUT_FORMATS))
def test_remove_all_leaves_no_comment_xmp_or_gps(tmp_path, fmt):
    xmp = b"<x:xmpmeta><exif:GPSLatitude>SEGRETO</exif:GPSLatitude></x:xmpmeta>"
    for ext, src_fmt, params in ((".jpg", "JPEG", {"comment": b"SEGRETO", "xmp": xmp}), (".heic", "HEIF", {"xmp": xmp}),
                                 (".webp", "WEBP", {"xmp": xmp}), (".avif", "AVIF", {"xmp": xmp})):
        src = make(tmp_path / f"s{ext}", src_fmt, exif=make_exif(), **params)
        out, *_ = core.convert_image(src, ConvertOptions(out_format=fmt, metadata="Rimuovi tutti"))
        data = open(out, "rb").read()
        assert b"SEGRETO" not in data and b"MarcaProva" not in data
        assert exif_of(out)[1] == {}


@pytest.mark.parametrize("fmt", ["JPG", "PNG", "WEBP", "AVIF"])
def test_remove_gps_keeps_the_rest_and_rotates(tmp_path, fmt):
    src = make(tmp_path / "s.jpg", exif=make_exif())
    out, *_ = core.convert_image(src, ConvertOptions(out_format=fmt, metadata="Rimuovi GPS"))
    exif, gps = exif_of(out)
    assert exif[271] == "MarcaProva" and gps == {} and core.ORIENTATION not in exif
    assert core.image_info(out)["size"] == (40, 80)


# ---------------------------------------------------------------- metadati

@pytest.mark.parametrize("ext,fmt", [(".jpg", "JPEG"), (".png", "PNG"), (".webp", "WEBP"), (".avif", "AVIF"),
                                     (".tif", "TIFF"), (".heic", "HEIF"), (".heif", "HEIF")])
@pytest.mark.parametrize("mode", ["all", "gps"])
def test_strip_in_place(tmp_path, ext, fmt, mode):
    src = make(tmp_path / f"a{ext}", fmt, exif=make_exif())
    before = core.open_image(src).size
    assert core.strip_metadata(src, mode) == src
    exif, gps = exif_of(src)
    assert gps == {}
    assert exif.get(271) == (None if mode == "all" else "MarcaProva")
    assert core.open_image(src).size == before == (40, 80)
    assert os.listdir(tmp_path) == [f"a{ext}"]


@pytest.mark.parametrize("ext,fmt", [(".jpg", "JPEG"), (".png", "PNG"), (".webp", "WEBP")])
def test_strip_is_lossless(tmp_path, ext, fmt):
    src = str(tmp_path / f"a{ext}")
    Image.effect_noise((64, 64), 60).convert("RGB").save(src, fmt, exif=make_exif(1))
    out = core.strip_metadata(src, "all", str(tmp_path / f"b{ext}"))
    assert pixels(src) == pixels(out)


@pytest.mark.parametrize("ext,fmt", [(".gif", "GIF"), (".webp", "WEBP"), (".png", "PNG"), (".tif", "TIFF")])
def test_strip_keeps_every_frame(tmp_path, ext, fmt):
    src = str(tmp_path / f"a{ext}")
    frames = [Image.new("RGB", (20, 20), c) for c in ("red", "green", "blue")]
    frames[0].save(src, fmt, save_all=True, append_images=frames[1:])
    core.strip_metadata(src, "all")
    with Image.open(src) as img:
        assert img.n_frames == 3
        img.seek(2)
        assert img.convert("RGB").getpixel((3, 3))[2] > 200


def test_strip_gif_comment(tmp_path):
    src = make(tmp_path / "a.gif", "GIF", comment=b"SEGRETO")
    core.strip_metadata(src, "all")
    assert b"SEGRETO" not in open(src, "rb").read()
    core.open_image(src)


def test_strip_png_text(tmp_path):
    info = PngImagePlugin.PngInfo()
    info.add_text("Author", "SEGRETO")
    info.add_itxt("XML:com.adobe.xmp", "<GPSLatitude>SEGRETO</GPSLatitude>", zip=True)
    src = make(tmp_path / "a.png", "PNG", pnginfo=info)
    core.strip_metadata(src, "all")
    with Image.open(src) as img:
        img.load()
        assert not img.text


@pytest.mark.parametrize("mode", ["all", "gps"])
def test_strip_jpeg_removes_gps_from_xmp_and_trailer(tmp_path, mode):
    src = make(tmp_path / "a.jpg", xmp=b"<x:xmpmeta><exif:GPSLatitude>45</exif:GPSLatitude></x:xmpmeta>")
    second = tmp_path / "b.jpg"
    make(second, exif=make_exif())
    with open(src, "ab") as f:
        f.write(second.read_bytes() + b"....ftypmp42....\xa9xyz+45.0+009.0/")
    assert core.metadata.has_embedded_gps(src)
    core.strip_metadata(src, mode)
    data = open(src, "rb").read()
    assert b"GPSLatitude" not in data and b"\xa9xyz" not in data and b"MarcaProva" not in data
    assert data.endswith(b"\xff\xd9")
    core.open_image(src)


def test_strip_progressive_jpeg(tmp_path):
    src = str(tmp_path / "a.jpg")
    Image.effect_noise((200, 200), 80).save(src, progressive=True)
    before = pixels(src)
    core.strip_metadata(src, "all")
    assert pixels(src) == before


@pytest.mark.parametrize("ext,fmt", [(".jpg", "JPEG"), (".png", "PNG"), (".gif", "GIF"), (".webp", "WEBP")])
def test_truncated_file_is_left_untouched(tmp_path, ext, fmt):
    src = str(tmp_path / f"a{ext}")
    Image.effect_noise((64, 64), 60).convert("RGB").save(src, fmt)
    data = open(src, "rb").read()
    for cut in (len(data) // 3, 30, 14):
        with open(src, "wb") as f:
            f.write(data[:cut])
        try:
            core.strip_metadata(src, "all")
        except (OSError, ValueError, SyntaxError):
            assert open(src, "rb").read() == data[:cut]


def test_copy_never_overwrites(tmp_path):
    src = make(tmp_path / "a.jpg")
    first = core.strip_metadata(src, "all", str(tmp_path / "a_clean.jpg"))
    second = core.strip_metadata(src, "all", str(tmp_path / "a_clean.jpg"))
    assert first != second


def test_metadata_reports_gps_hidden_in_xmp(tmp_path):
    src = make(tmp_path / "a.jpg", xmp=b"<x:xmpmeta><exif:GPSLatitude>45</exif:GPSLatitude></x:xmpmeta>")
    assert "presente" in dict(core.read_metadata(src))["GPS"]


def test_invalid_exposure_does_not_hide_the_metadata():
    assert core._format_exif("ExposureTime", float("nan")) == "nan"
    assert core._format_exif("ExposureTime", 0.005) == "1/200 s"


def test_failed_write_keeps_the_original(tmp_path, monkeypatch):
    src = make(tmp_path / "a.jpg")
    before = open(src, "rb").read()
    monkeypatch.setattr(os, "replace", lambda *a: (_ for _ in ()).throw(OSError("disco pieno")))
    with pytest.raises(OSError):
        core.strip_metadata(src, "all")
    assert open(src, "rb").read() == before and os.listdir(tmp_path) == ["a.jpg"]


# ---------------------------------------------------------------- collage

def test_open_image_releases_the_file(tmp_path):
    src = str(tmp_path / "a.gif")
    frames = [Image.new("RGB", (20, 20), c) for c in ("red", "green")]
    frames[0].save(src, save_all=True, append_images=frames[1:])
    img = core.open_image(src)
    os.remove(src)
    assert img.size == (20, 20)


@pytest.mark.parametrize("ext,fmt", [(".jpg", "JPEG"), (".png", "PNG"), (".webp", "WEBP"), (".avif", "AVIF"),
                                     (".tif", "TIFF"), (".heic", "HEIF")])
def test_oriented_size_matches_decoded_size(tmp_path, ext, fmt):
    src = make(tmp_path / f"a{ext}", fmt, exif=make_exif())
    assert core.oriented_size(src) == core.open_image(src).size


def test_collage_geometry_and_background(tmp_path):
    a = make(tmp_path / "a.png", "PNG", size=(100, 100), mode="RGBA", color=(0, 0, 0, 0))
    b = make(tmp_path / "b.png", "PNG", size=(100, 100))
    img = core.build_collage([a, b], "Orizzontale", spacing=10, margin=5, bg="#0000ff")
    assert img.size == (220, 110)
    assert img.getpixel((50, 50)) == (0, 0, 255)
    assert img.getpixel((160, 50)) == (255, 0, 0)


def test_collage_does_not_reserve_empty_columns(tmp_path):
    a = make(tmp_path / "a.jpg", size=(50, 50))
    assert core.build_collage([a, a], "Griglia", columns=6, spacing=0, margin=0).size == (100, 50)


def test_huge_collage_is_scaled_down():
    cols, rows, w, h = core._collage_geometry([(4000, 3000)] * 900, "Griglia", 0, 20, 20, 1600)
    assert cols * w * rows * h <= core.MAX_COLLAGE_PIXELS * 1.02
    cols, _, w, _ = core._collage_geometry([(4000, 3000)] * 200, "Orizzontale", 0, 20, 20, 1600)
    assert cols * w + 199 * 20 + 40 <= 65_535


def test_thumbnail_of_palette_image(tmp_path):
    src = str(tmp_path / "p.gif")
    Image.new("P", (400, 200)).save(src)
    assert core.open_image(src, (100, 100)).size == (100, 50)


# ---------------------------------------------------------------- rinomina

def touch(folder, *names):
    out = []
    for n in names:
        (folder / n).write_text(n)
        out.append(str(folder / n))
    return out


def names(plan):
    return [os.path.basename(new) for _, new in plan]


def test_renumbering_shifts_names_without_suffixes(tmp_path):
    files = touch(tmp_path, "img_1.jpg", "img_2.jpg", "img_3.jpg")
    plan = core.plan_rename(files, "img_{n}", start=2)
    assert names(plan) == ["img_2.jpg", "img_3.jpg", "img_4.jpg"]
    core.apply_rename(plan)
    assert (tmp_path / "img_4.jpg").read_text() == "img_3.jpg"
    core.apply_rename([(new, old) for old, new in plan])
    assert (tmp_path / "img_1.jpg").read_text() == "img_1.jpg"


def test_plan_avoids_files_outside_the_batch(tmp_path):
    files = touch(tmp_path, "a.jpg")
    touch(tmp_path, "x.jpg")
    assert names(core.plan_rename(files, "x")) == ["x_1.jpg"]


def test_same_name_for_all_is_numbered(tmp_path):
    files = touch(tmp_path, "a.jpg", "b.jpg", "c.jpg")
    assert names(core.plan_rename(files, "x")) == ["x.jpg", "x_1.jpg", "x_2.jpg"]


def test_case_only_rename(tmp_path):
    files = touch(tmp_path, "Foto.jpg")
    core.apply_rename(core.plan_rename(files, "{nome}", case="MAIUSCOLO"))
    assert os.listdir(tmp_path) == ["FOTO.jpg"]


@pytest.mark.parametrize("fail_at", [1, 2, 3, 4, 5])
def test_failed_rename_restores_every_name(tmp_path, monkeypatch, fail_at):
    files = touch(tmp_path, "1.jpg", "2.jpg", "3.jpg")
    plan = core.plan_rename(files, "{n}", start=2)
    real, calls = os.rename, [0]

    def flaky(a, b):
        calls[0] += 1
        if calls[0] == fail_at:
            raise PermissionError("in uso")
        real(a, b)
    monkeypatch.setattr(os, "rename", flaky)
    with pytest.raises(PermissionError):
        core.apply_rename(plan)
    assert {f.name: f.read_text() for f in tmp_path.iterdir()} == {n: n for n in ("1.jpg", "2.jpg", "3.jpg")}


def test_number_format_cannot_exhaust_memory(tmp_path):
    files = touch(tmp_path, "a.jpg")
    assert names(core.plan_rename(files, "{n:03}")) == ["001.jpg"]
    with pytest.raises(ValueError):
        core.plan_rename(files, "{n:0999999999}")


@pytest.mark.parametrize("raw,clean", [("CON", "_CON"), ("com1.x", "_com1.x"), ("a/b:c", "a_b_c"), (" .. ", "file"),
                                       ("Concerto", "Concerto"), ("..\\..\\x", "_.._x")])
def test_sanitize(raw, clean):
    assert core.sanitize(raw) == clean


def test_dimensions_token(tmp_path):
    src = make(tmp_path / "a.jpg", exif=make_exif())
    assert names(core.plan_rename([src], "{larghezza}x{altezza}")) == ["40x80.jpg"]


def test_scan_folder(tmp_path):
    (tmp_path / "sub").mkdir()
    touch(tmp_path, "b.jpg", "a.PNG", "note.txt")
    touch(tmp_path / "sub", "c.heic")
    assert [os.path.basename(p) for p in core.scan_folder(str(tmp_path))] == ["a.PNG", "b.jpg"]
    assert len(core.scan_folder(str(tmp_path), recursive=True)) == 3


# ---------------------------------------------------------------- casi trovati dalla revisione

def save_heic(path, colors, **params):
    frames = [Image.new("RGB", (64, 64), c) for c in colors]
    frames[0].save(path, "HEIF", save_all=True, append_images=frames[1:], **params)
    return str(path)


def test_original_with_more_images_is_kept(tmp_path):
    heic = save_heic(tmp_path / "a.heic", ("red", "green", "blue"))
    mpo = str(tmp_path / "b.jpg")
    Image.new("RGB", (64, 64), "red").save(mpo, "MPO", save_all=True, append_images=[Image.new("RGB", (64, 64), "blue")])
    for src in (heic, mpo):
        before = open(src, "rb").read()
        result = core.convert_image(src, ConvertOptions(delete_original=True))
        assert "conservato" in result.note and result.path != src
        assert open(src, "rb").read() == before


def test_locked_original_still_reports_the_conversion(tmp_path):
    src = make(tmp_path / "a.png", "PNG")
    with open(src, "rb"):
        result = core.convert_image(src, ConvertOptions(delete_original=True))
    assert os.path.exists(result.path) and os.path.exists(src) and "originale conservato" in result.note


@pytest.mark.parametrize("ext,fmt", [(".jpg", "JPEG"), (".png", "PNG"), (".webp", "WEBP"), (".avif", "AVIF"),
                                     (".tif", "TIFF"), (".heic", "HEIF")])
def test_gps_inside_the_exif_xmp_tag_is_removed(tmp_path, ext, fmt):
    exif = Image.Exif()
    exif[271] = "MarcaProva"
    exif[700] = b"<x exif:GPSLatitude='45,1N'/>"
    src = make(tmp_path / f"a{ext}", fmt, exif=exif.tobytes())
    out = core.convert_image(src, ConvertOptions(metadata="Rimuovi GPS")).path
    core.strip_metadata(src, "gps")
    assert b"GPSLatitude" not in open(src, "rb").read() + open(out, "rb").read()
    assert exif_of(src)[0][271] == "MarcaProva"


def test_gps_mode_drops_other_xmp_coordinates(tmp_path):
    src = make(tmp_path / "a.jpg", xmp=b"<x geo:lat='45.1' geo:long='9.1'/>")
    core.strip_metadata(src, "gps")
    assert b"geo:lat" not in open(src, "rb").read()


def test_high_bit_depth_is_not_reduced_in_place(tmp_path):
    import struct
    src = str(tmp_path / "a.tif")
    tags = [(256, 3, 1, 2), (257, 3, 1, 1), (258, 3, 3, 122), (259, 3, 1, 1), (262, 3, 1, 2), (273, 4, 1, 128),
            (277, 3, 1, 3), (278, 3, 1, 1), (279, 4, 1, 12)]
    data = b"II*\x00\x08\x00\x00\x00" + struct.pack("<H", 9) + b"".join(struct.pack("<HHII", *t) for t in tags)
    data = data.ljust(122, b"\x00") + struct.pack("<3H", 16, 16, 16) + bytes(range(12))
    with open(src, "wb") as f:
        f.write(data)
    with pytest.raises(ValueError, match="8 bit"):
        core.strip_metadata(src, "all")
    assert open(src, "rb").read() == data
    core.strip_metadata(src, "all", str(tmp_path / "b.tif"))


def test_heic_primary_image_stays_primary(tmp_path):
    src = save_heic(tmp_path / "a.heic", ("red", "blue"), primary_index=1)
    core.strip_metadata(src, "all")
    assert core.open_image(src).convert("RGB").getpixel((30, 30))[2] > 200


def test_strip_keeps_avif_timing_and_tiff_resolution(tmp_path):
    avif, tiff = str(tmp_path / "a.avif"), str(tmp_path / "a.tif")
    Image.new("RGB", (32, 32), "red").save(avif, save_all=True, append_images=[Image.new("RGB", (32, 32), "blue")], duration=500)
    Image.new("RGB", (32, 32), "red").save(tiff, dpi=(300, 300))
    core.strip_metadata(avif, "all")
    core.strip_metadata(tiff, "all")
    with Image.open(avif) as img:
        img.load()
        assert img.info["duration"] == 500
    with Image.open(tiff) as img:
        assert round(img.info["dpi"][0]) == 300


def test_strip_keeps_the_file_date(tmp_path):
    src = make(tmp_path / "a.jpg")
    os.utime(src, (1_000_000_000, 1_000_000_000))
    core.strip_metadata(src, "all")
    copy = core.strip_metadata(src, "all", str(tmp_path / "b.jpg"))
    assert os.path.getmtime(src) == os.path.getmtime(copy) == 1_000_000_000


def test_unknown_blocks_are_removed(tmp_path):
    png, jpg = make(tmp_path / "a.png", "PNG"), make(tmp_path / "a.jpg")
    data = open(png, "rb").read()
    with open(png, "wb") as f:
        f.write(data[:-12] + core.metadata._png_chunk(b"caBX", b"SEGRETO") + data[-12:])
    data = open(jpg, "rb").read()
    with open(jpg, "wb") as f:
        f.write(data[:2] + b"\xff\xe0\x00\x0eJFXX\x00SEGRETO" + b"\xff\xee\x00\x09SEGRETO" + data[2:])
    for src in (png, jpg):
        core.strip_metadata(src, "all")
        assert b"SEGRETO" not in open(src, "rb").read()
        core.open_image(src)


def test_rollback_continues_past_a_second_failure(tmp_path, monkeypatch):
    files = touch(tmp_path, "r0.jpg", "r1.jpg", "r2.jpg", "r3.jpg")
    real = os.rename

    def flaky(a, b):
        if "r3" in a or (b.endswith("r1.jpg") and "__ren__" in a):
            raise PermissionError("in uso")
        real(a, b)
    monkeypatch.setattr(os, "rename", flaky)
    with pytest.raises(OSError, match="era r1.jpg"):
        core.apply_rename([(f, os.path.join(str(tmp_path), "x" + os.path.basename(f)))
                           for f in files])
    left = sorted(os.listdir(tmp_path))
    assert {"r0.jpg", "r2.jpg", "r3.jpg"} < set(left) and all(core.is_image(n) for n in left)


def test_large_exif_converts_to_jpeg(tmp_path):
    exif = Image.Exif()
    exif[271] = "MarcaProva"
    exif.get_ifd(0x8769)[0x927C] = b"x" * 70_000
    src = make(tmp_path / "a.png", "PNG", exif=exif.tobytes())
    assert exif_of(core.convert_image(src, ConvertOptions()).path)[0][271] == "MarcaProva"


@pytest.mark.parametrize("mode", ["I", "F"])
def test_deep_tiff_converts_to_png(tmp_path, mode):
    src = str(tmp_path / "a.tif")
    Image.new(mode, (20, 20), 100).save(src)
    core.open_image(core.convert_image(src, ConvertOptions(out_format="PNG")).path)


# ---------------------------------------------------------------- PDF

@pytest.mark.parametrize("page", core.PDF_PAGES)
def test_pdf_structure_and_privacy(tmp_path, page):
    paths = [make(tmp_path / "a.jpg", size=(300, 200), exif=make_exif(), comment=b"SEGRETO"),
             make(tmp_path / "b.png", "PNG", mode="RGBA", color=(0, 0, 255, 90)), make(tmp_path / "c.png", "PNG", mode="L", color=9)]
    seen = []
    data = core.build_pdf(paths, page, on_page=seen.append)
    assert seen == [1, 2, 3] and data.count(b"/Type/Page/") == 3
    assert b"SEGRETO" not in data and b"MarcaProva" not in data and b"Exif" not in data
    start = int(re.search(rb"startxref\n(\d+)", data).group(1))
    offsets = [int(o) for o in re.findall(rb"(\d{10}) 00000 n", data[start:])]
    assert all(data[o:].startswith(b"%d 0 obj" % n) for n, o in enumerate(offsets, 1))
    boxes = [tuple(map(float, b.split())) for b in re.findall(rb"MediaBox\[0 0 ([\d. ]+)\]", data)]
    assert boxes[0][0] < boxes[0][1] and boxes[2][0] > boxes[2][1]  # la prima è verticale per l'EXIF


def test_pdf_stops_when_asked(tmp_path):
    paths = [make(tmp_path / f"{i}.jpg") for i in range(3)]

    def stop(number):
        if number == 2:
            raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        core.build_pdf(paths, on_page=stop)


def test_wide_gamut_photos_keep_their_colours_in_collages(tmp_path):
    """Un profilo che scambia rosso e blu: se fosse ignorato il collage avrebbe i colori sbagliati."""
    profile = bytearray(ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes())
    r, b = profile.index(b"rXYZ"), profile.index(b"bXYZ")
    profile[r:r + 4], profile[b:b + 4] = b"bXYZ", b"rXYZ"
    src = make(tmp_path / "a.png", "PNG", size=(50, 50), color=(255, 0, 0), icc_profile=bytes(profile))
    r, _, b = core.build_collage([src, src], "Orizzontale", 0, 0, 0).getpixel((20, 20))
    assert b > 200 > r
