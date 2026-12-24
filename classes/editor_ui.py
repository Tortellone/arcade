"""Tema grafico ed elementi disegnati dell'editor di livelli."""

import functools
import re

import arcade
import arcade.gui
from PIL import Image, ImageDraw

FONT = ("Segoe UI", "Calibri", "Arial")

# Palette
CANVAS = (22, 24, 29, 255)
LEVEL_BG = (40, 44, 53, 255)
SURFACE = (30, 33, 40, 255)
RAISED = (43, 47, 57, 255)
HOVER = (56, 61, 74, 255)
BORDER = (62, 68, 82, 255)
TEXT = (232, 235, 241, 255)
MUTED = (147, 155, 171, 255)
DISABLED = (92, 98, 112, 255)
ACCENT = (76, 141, 255, 255)
ACCENT_DARK = (38, 66, 118, 255)
SUCCESS = (46, 160, 97, 255)
DANGER = (214, 73, 73, 255)
DANGER_DARK = (92, 42, 46, 255)
WHITE = (255, 255, 255, 255)
WARNING = (251, 176, 64, 255)


@functools.lru_cache(maxsize=512)
def _box_texture(width, height, fill, border, radius):
    """Rettangolo arrotondato, disegnato a 4x e ridotto per avere bordi morbidi."""
    s = 4
    img = Image.new("RGBA", (width * s, height * s), (*(border or fill)[:3], 0))
    ImageDraw.Draw(img).rounded_rectangle(
        (0, 0, width * s - 1, height * s - 1), radius * s, fill=fill, outline=border, width=s if border else 0,
    )
    return arcade.Texture(img.resize((width, height), Image.Resampling.LANCZOS))


def draw_box(x, y, width, height, fill, border=None, radius=5):
    """Disegna un riquadro arrotondato con l'angolo in basso a sinistra in (x, y)."""
    width, height = max(1, int(width)), max(1, int(height))
    texture = _box_texture(width, height, tuple(fill), tuple(border) if border else None, radius)
    arcade.draw_texture_rect(texture, arcade.LBWH(int(x), int(y), width, height))


@functools.lru_cache(maxsize=1024)
def _text(text, x, y, color, size, bold, anchor_x):
    return arcade.Text(text, x, y, color, size, font_name=FONT, bold=bold, anchor_x=anchor_x, anchor_y="center")


def draw_label(text, x, y, color=TEXT, size=10, bold=False, anchor_x="left"):
    """Disegna un testo centrato in verticale su y e restituisce la sua larghezza."""
    label = _text(str(text), int(x), int(y), tuple(color), size, bold, anchor_x)
    label.draw()
    return label.content_width


@functools.lru_cache(maxsize=64)
def background_image(path, modified):
    """(texture, larghezza originale) di uno sfondo, o None se non e' leggibile.

    La texture e' ridotta a meta': gli sfondi sono grandi e numerosi, a dimensione
    piena riempirebbero la memoria video condivisa con il resto dell'editor.
    """
    try:
        with Image.open(path) as img:
            width, height = img.size
            img = img.convert("RGBA").resize((max(1, width // 2), max(1, height // 2)), Image.Resampling.BILINEAR)
    except Exception:
        return None
    return arcade.Texture(img), width


@functools.lru_cache(maxsize=64)
def stack_thumbnail(files):
    """Anteprima di piu' strati sovrapposti. `files` contiene coppie (percorso, data)."""
    result = None
    for path, _ in files:
        try:
            with Image.open(path) as img:
                layer = img.convert("RGBA").resize((102, 58), Image.Resampling.BILINEAR)
        except Exception:
            continue
        result = layer if result is None else Image.alpha_composite(result, layer)
    return arcade.Texture(result) if result else None


@functools.lru_cache(maxsize=256)
def thumbnail(path, modified):
    """Anteprima di un'immagine, o None se non e' leggibile. `modified` aggiorna la cache."""
    try:
        with Image.open(path) as img:
            img = img.convert("RGBA")
    except Exception:
        return None
    img.thumbnail((102, 92), Image.Resampling.LANCZOS)
    return arcade.Texture(img)


@functools.lru_cache(maxsize=64)
def first_frame(path, modified):
    """Primo fotogramma di uno sprite sheet _RxC, ridotto ad anteprima, o None se non e' leggibile."""
    match = re.search(r"_(\d+)x(\d+)\.\w+$", path)
    try:
        rows, columns = int(match[1]), int(match[2])
        with Image.open(path) as img:
            img = img.convert("RGBA").crop((0, 0, img.width // columns, img.height // rows))
    except Exception:
        return None
    img.thumbnail((48, 48), Image.Resampling.LANCZOS)
    return arcade.Texture(img)


def _style(bg, hover, border=None, color=TEXT):
    make = arcade.gui.UIFlatButton.UIStyle
    base = {"font_size": 11, "font_name": FONT, "font_color": color, "border": border, "border_width": 1 if border else 0}
    return {
        "normal": make(bg=bg, **base),
        "hover": make(bg=hover, **base),
        "press": make(bg=bg, **base),
        "disabled": make(bg=SURFACE, **{**base, "font_color": DISABLED}),
    }


BUTTON_PRIMARY = _style(ACCENT, (104, 160, 255, 255), color=WHITE)
BUTTON_SECONDARY = _style(RAISED, HOVER, BORDER)
BUTTON_DANGER = _style(DANGER_DARK, DANGER, DANGER)
