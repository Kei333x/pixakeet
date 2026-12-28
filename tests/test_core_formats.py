"""Formati insoliti: profondità, trasparenze, TIFF, animazioni ed EXIF riscritti."""
import io
import os
import re
import struct
import sys

import pillow_heif
import pytest
from PIL import ExifTags, Image

from pixakeet import core, metadata, trash
from pixakeet.core import ConvertOptions

from .conftest import EXE_HEIF

EXIF, GPS = ExifTags.IFD.Exif, ExifTags.IFD.GPSInfo


def exif(orientation=None):
    e = Image.Exif()
    e[271] = "Marca"
    if orientation:
        e[ExifTags.Base.Orientation] = orientation
    e.get_ifd(EXIF).update({36867: "2020:01:02 03:04:05", 37500: b"NOTE" * 20})
    e.get_ifd(GPS).update({1: "N", 2: (45.0, 30.0, 0.0), 3: "E", 4: (9.0, 10.0, 0.0)})
    return e


def tag_compression(img, name):
    img.info["compression"] = name
    return img


def noise(size=(700, 500)):
    return Image.frombytes("RGB", size, os.urandom(size[0] * size[1] * 3))


@pytest.mark.parametrize("quality", [90, 100])
def test_very_noisy_photos_become_jpeg(tmp_path, quality):
    noise().save(tmp_path / "a.png")
    out = core.convert_image(str(tmp_path / "a.png"), ConvertOptions(quality=quality)).path
    assert Image.open(out).size == (700, 500)
    Image.open(out).load()
    assert core.build_pdf([str(tmp_path / "a.png")], weight="Massimo").startswith(b"%PDF")
    assert os.path.exists(core.save_image(noise(), str(tmp_path / "c.jpg"), quality=95))


@pytest.mark.parametrize("compression", ["tiff_adobe_deflate", "tiff_lzw", None])
def test_gps_leaves_a_tiff_with_shooting_data(tmp_path, monkeypatch, compression):
    path = str(tmp_path / "a.tif")
    image = Image.effect_mandelbrot((90, 60), (-2, -1, 1, 1), 50).convert("RGB")
    image.save(path, exif=exif().tobytes())
    if compression:  # Pillow non scrive un TIFF compresso con dati di scatto: si finge che lo fosse
        monkeypatch.setattr(metadata.Image, "open", lambda *a, real=Image.open, **k: tag_compression(real(*a, **k), compression))
    out = core.strip_metadata(path, "gps", str(tmp_path / "out.tif"))
    monkeypatch.undo()
    with Image.open(out) as img:
        assert GPS not in img.getexif() and img.getexif()[271] == "Marca"
        assert img.getexif().get_ifd(EXIF)[36867] == "2020:01:02 03:04:05"
        assert img.convert("RGB").tobytes() == image.tobytes()


@pytest.mark.parametrize("choice, has_gps", [("Mantieni", True), ("Rimuovi GPS", False), ("Rimuovi tutti", None)])
@pytest.mark.parametrize("target", ["JPG", "PNG", "WEBP"])
def test_converting_a_tiff_keeps_the_shooting_data(tmp_path, choice, has_gps, target):
    path = str(tmp_path / "a.tif")
    e = exif(6)
    e[33723] = b"didascalia"
    Image.new("RGB", (80, 40), "red").save(path, exif=e.tobytes())
    with Image.open(core.convert_image(path, ConvertOptions(out_format=target, metadata=choice)).path) as img:
        result = img.getexif()
        assert img.size == (40, 80) and 33723 not in result and ExifTags.Base.Orientation not in result
        if has_gps is None:
            assert not len(result)
        else:
            assert result[271] == "Marca" and result.get_ifd(EXIF)[36867] == "2020:01:02 03:04:05"
            assert bool(result.get_ifd(GPS)) is has_gps


@pytest.mark.parametrize("orientation", range(1, 9))
def test_animated_avif_with_orientation(tmp_path, orientation):
    first = Image.new("RGB", (64, 32), "red")
    first.paste("blue", (0, 0, 16, 16))
    buf = io.BytesIO()
    first.save(buf, "AVIF", save_all=True, append_images=[Image.new("RGB", (64, 32), "green")], quality=100)

    img = Image.open(buf)
    tags = img.getexif()
    tags[ExifTags.Base.Orientation] = orientation
    params, frames = {}, []
    metadata.reencode_clean(img, "all", lambda f, p: (frames.extend(f), params.update(p)))
    expected = Image.Exif()
    expected[ExifTags.Base.Orientation] = orientation
    reference = first.copy()
    reference.info["exif"] = expected.tobytes()
    turned = core.ImageOps.exif_transpose(reference)
    assert len(frames) == 2 and frames[0].size == turned.size and "exif" not in params
    spots = [(3, 3), (turned.width - 4, 3), (3, turned.height - 4), (turned.width - 4, turned.height - 4)]
    assert [frames[0].getpixel(p)[2] > 128 for p in spots] == [turned.getpixel(p)[2] > 128 for p in spots]
    assert Image.open(io.BytesIO(core._save_frames(frames, "AVIF", params))).n_frames == 2


@pytest.mark.parametrize("ext", ["png", "tif"])
def test_sixteen_bit_grey_has_thumbnails_and_pdf(tmp_path, ext):
    path = str(tmp_path / f"a.{ext}")
    Image.new("I;16", (3000, 2400), 257 * 100).save(path)
    for size in ((34, 34), (300, 200)):
        assert abs(core.open_image(path, size).convert("L").getpixel((5, 5)) - 100) <= 1
    assert core.build_pdf([path], weight="Leggero").startswith(b"%PDF")


def test_floating_point_tiff_is_not_black(tmp_path):
    path = str(tmp_path / "a.tif")
    Image.new("F", (50, 40), 0.5).save(path)
    assert abs(Image.open(core.convert_image(path, ConvertOptions()).path).convert("L").getpixel((5, 5)) - 127) <= 2


@pytest.mark.parametrize("target, expected", [("JPG", (255, 255, 255, 255)), ("WEBP", 0), ("AVIF", 0), ("PNG", 0)])
def test_colour_marked_as_transparent(tmp_path, target, expected):
    path = str(tmp_path / "a.png")
    img = Image.new("RGB", (60, 40), (255, 0, 255))
    img.paste((10, 200, 10), (20, 10, 40, 30))
    img.save(path, transparency=(255, 0, 255))
    out = Image.open(core.convert_image(path, ConvertOptions(out_format=target)).path).convert("RGBA").getpixel((2, 2))
    assert out[3] == 0 if expected == 0 else all(abs(a - b) < 4 for a, b in zip(out, expected, strict=True))


def test_photo_with_a_video_stays(tmp_path, fake_trash):
    path = tmp_path / "a.jpg"
    Image.new("RGB", (60, 40)).save(path)
    plain = path.read_bytes()
    assert not metadata.has_attached_media(plain) and not metadata.has_attached_media(plain + b"\0" * 50 + b"SEFT")
    path.write_bytes(plain + struct.pack(">I", 24) + b"ftypmp42" + b"\0" * 500)
    assert "video" in core.convert_image(str(path), ConvertOptions(delete_original=True)).note
    assert not fake_trash and path.exists()


def test_unreachable_weight_is_reported(tmp_path):
    noise((230, 210)).save(tmp_path / "a.png")
    result = core.convert_image(str(tmp_path / "a.png"), ConvertOptions(max_kb=1))
    assert "peso richiesto" in result.warning and not result.note
    assert not core.convert_image(str(tmp_path / "a.png"), ConvertOptions(max_kb=5000)).warning


def test_long_collage_never_exceeds_the_jpeg_side():
    for n in (3243, 1000, 2999):
        cols, rows, w, h = core._collage_geometry([(60, 40)] * n, "Orizzontale", 0, 0, 0, 1600)
        assert cols * w <= core.MAX_JPEG_SIDE and rows * h <= core.MAX_JPEG_SIDE


@pytest.mark.skipif(sys.platform != "win32", reason="data di creazione modificabile solo su Windows")
def test_overwriting_keeps_both_dates(tmp_path):
    path = tmp_path / "a.jpg"
    Image.new("RGB", (60, 40)).save(path, exif=exif())
    old = os.stat(path)
    os.utime(path, ns=(old.st_atime_ns, old.st_mtime_ns - 10**15))
    core._set_creation_time(str(path), type("T", (), {"st_birthtime_ns": old.st_birthtime_ns - 2 * 10**15}))
    before = os.stat(path)
    assert before.st_birthtime_ns < old.st_birthtime_ns
    core.strip_metadata(str(path), "all")
    after = os.stat(path)
    assert (after.st_mtime_ns, after.st_birthtime_ns) == (before.st_mtime_ns, before.st_birthtime_ns)


@pytest.mark.parametrize("order", ["<", ">"])
def test_gps_removal_leaves_every_other_exif_byte_in_place(tmp_path, order):
    """Le note del produttore contengono posizioni assolute: devono restare dov'erano."""
    e = exif(6)
    e.endian = order
    raw = e.tobytes()[6:]
    assert raw[:2] == (b"II" if order == "<" else b"MM")
    path = tmp_path / "a.jpg"
    Image.new("RGB", (60, 40)).save(path, exif=b"Exif\0\0" + raw)
    core.strip_metadata(str(path), "gps")
    data = path.read_bytes()
    kept = data[data.index(b"Exif\0\0") + 6:]
    assert kept.index(b"NOTE" * 20) == raw.index(b"NOTE" * 20)
    with Image.open(path) as img:
        result = img.getexif()
        assert GPS not in result and result[ExifTags.Base.Orientation] == 6 and result[271] == "Marca"
        assert result.get_ifd(EXIF)[37500] == b"NOTE" * 20
    assert struct.pack(order + "II", 45, 1) not in kept[:len(raw)]


@pytest.mark.parametrize("cut", range(8, 200, 7))
def test_damaged_exif_never_breaks_the_gps_removal(cut):
    raw = exif().tobytes()[6:]
    for broken in (raw[:cut], raw[:cut] + b"\xff" * 8 + raw[cut + 8:]):
        result = metadata._without_gps(broken)
        assert result is None or len(result) == len(broken)


def test_trash_respects_the_system_policy(tmp_path, monkeypatch):
    if sys.platform != "win32":
        pytest.skip("solo Windows")
    path = tmp_path / "a.txt"
    path.write_text("x")
    if trash.why_unavailable(str(path)):
        pytest.skip("Cestino non disponibile")
    monkeypatch.setattr(trash, "_forbidden_by_policy", lambda: True)
    assert "disattivato" in trash.why_unavailable(str(path))
    monkeypatch.undo()
    monkeypatch.setattr(trash, "_bin_settings", lambda root: (None, None))
    monkeypatch.setattr(trash.shutil, "disk_usage", lambda root: type("U", (), {"total": 10}))
    assert "troppo grande" in trash.why_unavailable(str(path))


def test_pdf_page_does_not_depend_on_the_weight(tmp_path):
    path = str(tmp_path / "a.jpg")
    Image.new("RGB", (3000, 2000)).save(path)
    boxes = {re.search(rb"MediaBox\[0 0 ([\d. ]+)\]", core.build_pdf([path], page="Come la foto", margin_mm=0, weight=w)).group(1)
             for w in core.PDF_WEIGHTS}
    assert boxes == {b"1440.00 960.00"}


def test_shrunk_photo_does_not_declare_the_old_size(tmp_path):
    e = exif()
    e.get_ifd(EXIF).update({40962: 4000, 40963: 3000})
    Image.new("RGB", (400, 300)).save(tmp_path / "a.jpg", exif=e)
    out = core.convert_image(str(tmp_path / "a.jpg"), ConvertOptions(crop="1:1", resize_mode="Lato lungo", resize_value=100)).path
    shooting = Image.open(out).getexif().get_ifd(EXIF)
    assert 36867 in shooting and 40962 not in shooting and 40963 not in shooting


def test_too_many_pixels_are_refused_before_decoding(tmp_path, monkeypatch):
    path = str(tmp_path / "a.png")
    Image.new("L", (300, 200)).save(path)
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 50_000)
    for action in (core.open_image, core.image_info, lambda p: core.convert_image(p, ConvertOptions()), core.strip_metadata):
        with pytest.raises(ValueError, match="troppo grande"):
            action(path)
    os.remove(path)  # nessuno lo tiene aperto


@pytest.mark.parametrize("order", [("a", "b"), ("b", "a")])
def test_file_with_the_right_name_keeps_it(tmp_path, order):
    paths = [str(tmp_path / f"{name}.jpg") for name in order]
    for path in paths:
        open(path, "wb").close()
    plan = {os.path.basename(old): os.path.basename(new) for old, new in core.plan_rename(paths, "", find="b", replace="a")}
    assert plan == {"a.jpg": "a.jpg", "b.jpg": "a_1.jpg"}


def test_video_location_is_found_but_random_bytes_are_not(tmp_path):
    path = tmp_path / "a.bin"
    path.write_bytes(b"\0" * 90 + b"\xa9xyz\x00\x12\x15\xc7+45.0700+007.6900/" + b"\0" * 50)
    assert all(core._has_embedded_gps(str(path), block) for block in (80, 92, 1000))
    path.write_bytes(b"\0" * 90 + b"\xa9xyz" + b"\x81\x90\x22\x07\x99" * 10)
    assert not core._has_embedded_gps(str(path))


@pytest.mark.skipif(not EXE_HEIF.exists(), reason="serve la libheif dell'exe: tools/libheif/build.ps1")
def test_suite_uses_the_heif_library_of_the_exe():
    assert list(pillow_heif.libheif_info()["encoders"]) == ["kvazaar", "mask"]


def test_sixteen_bit_grey_heic(tmp_path):
    """L'encoder dell'exe (Kvazaar) scrive solo 8 bit: il grigio profondo va ridotto prima."""
    path = str(tmp_path / "a.heic")
    core.write_new(path, core._save_frames([Image.new("I;16", (64, 48), 257 * 100)], "HEIF", {}))
    assert abs(Image.open(path).convert("L").getpixel((5, 5)) - 100) <= 2
    assert os.path.exists(core.strip_metadata(path, "all", str(tmp_path / "b.heic")))
    assert core.image_info(core.convert_image(path, ConvertOptions(out_format="Originale")).path)["format"] == "HEIF"
