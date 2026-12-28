import ctypes
import importlib.util
import os
import pathlib
import shutil

import pytest

from pixakeet import i18n, trash

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXE_HEIF = ROOT / "vendor/libheif/libheif.dll"


def use_heif_of_the_exe():
    """Windows riusa una DLL già caricata con lo stesso nome: così le prove usano la libheif dell'exe, non quella di pip."""
    site = pathlib.Path(importlib.util.find_spec("pillow_heif").origin).parent.parent
    copy = EXE_HEIF.parent / "prove" / next(site.glob("libheif-*.dll")).name
    if not copy.exists() or copy.read_bytes() != EXE_HEIF.read_bytes():
        copy.parent.mkdir(exist_ok=True)
        shutil.copy(EXE_HEIF, copy)
    ctypes.WinDLL(str(copy))


if EXE_HEIF.exists():
    use_heif_of_the_exe()


@pytest.fixture(autouse=True)
def italian():
    """I messaggi attesi nelle prove sono in italiano, che è anche la chiave delle traduzioni."""
    i18n.use("it")
    yield
    i18n.use("it")


@pytest.fixture(autouse=True)
def fake_trash(request, monkeypatch):
    """Le prove non riempiono il Cestino vero. Restituisce i percorsi che ci sarebbero finiti."""
    sent = []
    if "real_trash" not in request.keywords:
        monkeypatch.setattr(trash, "send", lambda path: (sent.append(path), os.remove(path)))
    return sent
