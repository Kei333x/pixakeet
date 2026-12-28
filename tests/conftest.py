import os

import pytest

from pixakeet import i18n, trash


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
