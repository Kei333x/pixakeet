"""Colori, carattere e immagini dell'interfaccia. Ogni colore è (tema chiaro, tema scuro)."""
import os
import sys

import customtkinter as ctk
from PIL import Image

ACCENT = ("#FF7A59", "#FF7A59")          # fondo dei pulsanti principali
ACCENT_HOVER = ("#FF9478", "#FF9478")
ON_ACCENT = ("#16324F", "#10263D")
MARK = ("#C9431D", "#FF8A6C")            # cursori, spunte e segni: devono staccare dal fondo
SELECTED = ("#FFE27A", "#34618C")        # voce scelta in un gruppo
SELECTED_HOVER = ("#FFD94F", "#3D6E9D")
SIDEBAR = ("#FFF3C4", "#0B1B2C")
SIDEBAR_HOVER = ("#FFE9A0", "#16324F")
BG = ("#FFFDF7", "#0F2338")
SURFACE = ("#FFFFFF", "#16304B")
SURFACE_2 = ("#EEF2F3", "#1F4060")
BORDER = ("#CFD8DC", "#345674")
FIELD = ("#73838F", "#87A5BF")           # contorno dei campi: almeno 3:1 sul fondo
TEXT = ("#16324F", "#FFF3C4")
MUTED = ("#4C6378", "#B5C6D3")
DANGER = ("#B3261E", "#FFA3A3")
SUCCESS = ("#17703F", "#7FE0A8")
ROW_SELECTED = ("#FFE9A0", "#34618C")

FONT = "Segoe UI"


def F(size=13, weight="normal"):
    return ctk.CTkFont(family=FONT, size=size, weight=weight)


def resource(*parts):
    """Percorso di un file del progetto: dentro l'exe sta nella cartella temporanea di PyInstaller."""
    return os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), *parts)


def asset(name):
    return resource("assets", name)


def picture(name, height, dark_name=None):
    light = Image.open(asset(name))
    dark = Image.open(asset(dark_name)) if dark_name else light
    return ctk.CTkImage(light, dark, size=(round(light.width * height / light.height), height))


def place(widget, **grid):
    """grid() che show() potrà ripetere."""
    widget.home = grid
    widget.grid(**grid)
    return widget


def show(widget, visible):
    """Mostra o nasconde. Non si usa grid_remove: quando cambia la scala dello schermo customtkinter
    rimette al suo posto ogni controllo nascosto in quel modo."""
    if visible:
        widget.grid(**widget.home)
    else:
        widget.grid_forget()
