"""Mappa dei livelli: un riquadro per livello e una freccia per ogni collegamento."""

import functools
import math
import os
import time

import arcade
from PIL import Image, ImageDraw

from . import config
from . import editor_ui as ui
from .config import LEVELS, WINDOW_WIDTH, WINDOW_HEIGHT

TOP_H, STATUS_H = 52, 28
BOX_W, BOX_H = 250, 196
GAP_X, GAP_Y = 120, 70
PREVIEW = (BOX_W - 16, 92)
MIN_ZOOM, MAX_ZOOM = 0.1, 2.0

WARNING = (251, 176, 64, 255)
GREEN = (74, 203, 128, 255)
LINK, LINK_BACK = (112, 160, 245, 255), (165, 140, 220, 255)


# ----------------------------------------------------------------------
# Struttura della mappa
# ----------------------------------------------------------------------

def find_links(levels):
    """Collegamenti tra livelli esistenti: {(partenza, arrivo): eventi}, per posizione nell'elenco."""
    positions = {level["id"]: i for i, level in enumerate(levels)}
    links = {}
    for i, level in enumerate(levels):
        for event, target in config.level_links(level):
            if target in positions:
                links.setdefault((i, positions[target]), []).append(event)
    return links


def find_distances(levels, links):
    """Passaggi necessari per arrivare a ogni livello da quello iniziale: {posizione: distanza}."""
    start = config.start_level_index(levels)
    distances, queue = {start: 0}, [start]
    for source in queue:
        for first, target in links:
            if first == source and target not in distances:
                distances[target] = distances[source] + 1
                queue.append(target)
    return distances


def find_problems(levels, links, distances):
    """Avvisi di ogni livello: {posizione: [testi]}."""
    ids = {level["id"] for level in levels}
    problems = {}
    for i, level in enumerate(levels):
        found = []
        if i not in distances:
            found.append("Non raggiungibile")
        missing = sorted({"?" if target is None else str(target)
                          for _, target in config.level_links(level) if target not in ids})
        if missing:
            found.append(f"Goto inesistente: {', '.join(missing)}")
        elif not has_win(level) and not any(first == i != target for first, target in links):
            found.append("Senza uscita")
        if found:
            problems[i] = found
    return problems


def has_win(level):
    return any(kind == "win" for sprite in level.get("sprites", [])
               for kind, _ in config.object_events(sprite).values())


def place_boxes(levels, distances):
    """Centro di ogni riquadro: una colonna per distanza, sotto i livelli non raggiungibili."""
    columns = {}
    for i, distance in distances.items():
        columns.setdefault(distance, []).append(i)
    step_x, step_y = BOX_W + GAP_X, BOX_H + GAP_Y
    places = {}
    for column, members in columns.items():
        for row, i in enumerate(members):
            places[i] = (column * step_x, ((len(members) - 1) / 2 - row) * step_y)
    lost = [i for i in range(len(levels)) if i not in distances]
    base = min(y for _, y in places.values()) - step_y - 60
    per_row = max(4, len(columns))
    for n, i in enumerate(lost):
        places[i] = (n % per_row * step_x, base - n // per_row * step_y)
    return places


# ----------------------------------------------------------------------
# Anteprime
# ----------------------------------------------------------------------

@functools.lru_cache(maxsize=128)
def _small_image(path, modified, scale):
    """Immagine ridotta di `scale`, o None se non e' leggibile."""
    try:
        with Image.open(path) as img:
            size = max(1, round(img.width * scale)), max(1, round(img.height * scale))
            return img.convert("RGBA").resize(size, Image.Resampling.BILINEAR)
    except Exception:
        return None


def _open_small(path, scale):
    file = config.find_image(path)
    return _small_image(file, os.path.getmtime(file), round(scale, 4)) if file else None


def _tile(canvas, image, left=0, top=0, right=None, bottom=None):
    """Ripete l'immagine nel rettangolo indicato, partendo dal basso a sinistra."""
    right, bottom = canvas.width if right is None else right, canvas.height if bottom is None else bottom
    area = Image.new("RGBA", (max(1, right - left), max(1, bottom - top)))
    if image.width < 2 or image.height < 2:
        image = image.resize(area.size)
    for x in range(0, area.width, image.width):
        for y in range(area.height - image.height, -image.height, -image.height):
            area.paste(image, (x, y))
    canvas.alpha_composite(area.crop((max(0, -left), max(0, -top), area.width, area.height)),
                           (max(0, left), max(0, top)))


def draw_preview(level, sprite_texture):
    """Disegna il livello intero in un'immagine grande il doppio di PREVIEW."""
    level_w, level_h = level.get("width", WINDOW_WIDTH), level.get("height", WINDOW_HEIGHT)
    scale = min(PREVIEW[0] * 2 / level_w, PREVIEW[1] * 2 / level_h)
    img = Image.new("RGBA", (max(1, round(level_w * scale)), max(1, round(level_h * scale))), ui.LEVEL_BG)

    kind = level.get("backgroundtype", "parallax")
    if kind == "texture":
        small = _open_small(level.get("backgroundtexture"), scale)
        if small:
            texture = arcade.load_texture(config.find_image(level["backgroundtexture"]))
            width, height = config.texture_size(level, texture)
            size = max(1, round(width * scale)), max(1, round(height * scale))
            _tile(img, small.resize(size))
    else:
        paths = level.get("parallaximages", []) if kind == "parallax" else [level.get("backgroundimage")]
        for path in paths:
            small = _open_small(path, scale)
            if small:
                # Nel gioco gli strati sono alti quanto lo schermo
                _tile(img, small.resize((small.width, max(1, round(WINDOW_HEIGHT * scale)))))
    img.alpha_composite(Image.new("RGBA", img.size, (22, 24, 29, 70)))

    draw = ImageDraw.Draw(img, "RGBA")
    for pf in level.get("platforms", []):
        left, right = round((pf["x"] - pf["width"] / 2) * scale), round((pf["x"] + pf["width"] / 2) * scale)
        top, bottom = round((level_h - pf["y"]) * scale), round((level_h - pf["y"] + pf["height"]) * scale)
        right, bottom = max(right, left + 2), max(bottom, top + 2)
        if right <= 0 or bottom <= 0 or left >= img.width or top >= img.height:
            continue
        small = _open_small(pf["texture"], scale) if pf.get("texture") else None
        if small:
            _tile(img, small, left, top, right, bottom)
        else:
            color = tuple(pf["color"])
            invisible = len(color) == 4 and color[3] == 0
            draw.rectangle((left, top, right - 1, bottom - 1), fill=(255, 255, 255, 60) if invisible else color)
    for sprite in level.get("sprites", []):
        texture, (cx, cy, width, height) = sprite_texture(sprite)
        size = max(5, round(width * scale)), max(5, round(height * scale))
        position = round(cx * scale - size[0] / 2), round((level_h - cy) * scale - size[1] / 2)
        if texture:
            frame = texture.image.convert("RGBA").resize(size, Image.Resampling.BILINEAR)
            img.paste(frame, position, frame)
        else:
            draw.rectangle((*position, position[0] + size[0], position[1] + size[1]), outline=(196, 132, 252, 255))
    return img


# ----------------------------------------------------------------------
# Vista
# ----------------------------------------------------------------------

class MapView(arcade.View):
    """Mappa dei livelli del progetto aperto in `editor`, comprese le modifiche non salvate."""

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.links = find_links(LEVELS)
        self.distances = find_distances(LEVELS, self.links)
        self.problems = find_problems(LEVELS, self.links, self.distances)
        self.places = place_boxes(LEVELS, self.distances)
        self.start = config.start_level_index()
        self.selected = editor.current_level_idx
        self.previews = {}
        self._missing_previews = sorted(range(len(LEVELS)), key=lambda i: self.distances.get(i, len(LEVELS)))
        self.camera = arcade.Camera2D()
        self.zoom = 1.0
        self.view_center = (0.0, 0.0)
        self.mouse = (-1, -1)
        self.rects = []  # pulsanti del frame: (x1, y1, x2, y2, funzione)
        self._press = None
        self._last_click = (None, 0.0)
        self.fit()

    # --- Vista e coordinate ---

    def _area(self):
        return 0, STATUS_H, self.window.width, self.window.height - TOP_H

    def fit(self):
        """Inquadra tutti i livelli."""
        xs, ys = [x for x, _ in self.places.values()], [y for _, y in self.places.values()]
        width, height = max(xs) - min(xs) + BOX_W + 60, max(ys) - min(ys) + BOX_H + 120
        left, bottom, right, top = self._area()
        self.zoom = max(MIN_ZOOM, min((right - left) / width, (top - bottom) / height, 1.0))
        self.view_center = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2

    def _to_world(self, x, y):
        left, bottom, right, top = self._area()
        return (self.view_center[0] + (x - (left + right) / 2) / self.zoom,
                self.view_center[1] + (y - (bottom + top) / 2) / self.zoom)

    def _box_at(self, x, y):
        left, bottom, right, top = self._area()
        if not (left <= x < right and bottom <= y < top):
            return None
        wx, wy = self._to_world(x, y)
        return next((i for i, (cx, cy) in self.places.items()
                     if abs(wx - cx) <= BOX_W / 2 and abs(wy - cy) <= BOX_H / 2), None)

    def _show_selected(self):
        """Sposta la vista quanto basta per vedere il livello selezionato."""
        left, bottom, right, top = self._area()
        x, y = self.places[self.selected]
        room_x = max(0, (right - left) / 2 / self.zoom - BOX_W / 2 - 20)
        room_y = max(0, (top - bottom) / 2 / self.zoom - BOX_H / 2 - 20)
        self.view_center = (max(x - room_x, min(self.view_center[0], x + room_x)),
                       max(y - room_y, min(self.view_center[1], y + room_y)))

    # --- Azioni ---

    def close(self):
        """Torna all'editor sul livello da cui si e' partiti."""
        self.window.show_view(self.editor)

    def open_level(self, index):
        if index != self.editor.current_level_idx:
            self.editor.load_level(index)
        self.window.show_view(self.editor)

    # --- Disegno ---

    def on_draw(self):
        self.clear(color=ui.CANVAS)
        self._build_preview()
        left, bottom, right, top = self._area()
        self.camera.match_window()
        # Il centro dell'area utile non e' quello della finestra
        self.camera.zoom = self.zoom
        self.camera.position = (self.view_center[0], self.view_center[1] + (self.window.height / 2 - (bottom + top) / 2) / self.zoom)
        hovered = None if self._press and self._press["moved"] else self._box_at(*self.mouse)
        focus = self.selected if hovered is None else hovered
        with self.camera.activate():
            lost = [self.places[i][1] for i in self.places if i not in self.distances]
            if lost:
                ui.draw_label("NON RAGGIUNGIBILI DAL LIVELLO INIZIALE", -BOX_W / 2,
                              max(lost) + BOX_H / 2 + 24, WARNING, 11, bold=True)
            # Prima i collegamenti degli altri livelli, sotto i riquadri; in primo piano quelli del livello in esame
            for link in self.links:
                if focus not in link:
                    self._draw_link(*link, alpha=110)
            view = (*self._to_world(left, bottom), *self._to_world(right, top))
            for i, (x, y) in self.places.items():
                if view[0] - BOX_W < x < view[2] + BOX_W and view[1] - BOX_H < y < view[3] + BOX_H:
                    self._draw_box(i, x, y, i == hovered)
            for link in self.links:
                if focus in link:
                    self._draw_link(*link, alpha=255)
        self._draw_bars(focus)

    def _build_preview(self):
        """Prepara un'anteprima per fotogramma: con molti livelli la mappa si apre comunque subito."""
        if not self._missing_previews:
            return
        i = self._missing_previews.pop(0)
        editor = self.editor

        def sprite_texture(sprite):
            texture = editor._sprite_texture(sprite)
            if texture:
                texture = config.flip_frames([texture], sprite.get("flipx"), sprite.get("flipy"))[0]
            return texture, editor._get_sprite_rect(sprite)

        self.previews[i] = arcade.Texture(draw_preview(LEVELS[i], sprite_texture))

    def _draw_box(self, i, x, y, hovered):
        level = LEVELS[i]
        left, bottom, top = x - BOX_W / 2, y - BOX_H / 2, y + BOX_H / 2
        selected = i == self.selected
        border = ui.ACCENT if selected else GREEN if i == self.start else WARNING if i in self.problems else ui.BORDER
        if selected:
            ui.draw_box(left - 3, bottom - 3, BOX_W + 6, BOX_H + 6, ui.ACCENT, radius=11)
        ui.draw_box(left, bottom, BOX_W, BOX_H, ui.HOVER if hovered else ui.RAISED, border, radius=8)
        ui.draw_box(left + 8, top - 8 - PREVIEW[1], *PREVIEW, ui.CANVAS, radius=4)
        preview = self.previews.get(i)
        if preview:
            arcade.draw_texture_rect(
                preview, arcade.XYWH(x, top - 8 - PREVIEW[1] / 2, preview.width / 2, preview.height / 2))
        name = level["name"] if len(level["name"]) <= 26 else level["name"][:24] + "..."
        ui.draw_label(name, left + 12, top - 118, size=12, bold=True)
        ui.draw_label(f"ID {level['id']}     {level.get('width', 1920)} x {level.get('height', 1080)}",
                      left + 12, top - 138, ui.MUTED, 9)
        sprites = [sp["name"].upper() for sp in level.get("sprites", [])]
        enemies = sum(name in (*config.GROUND_NPCS, "UFO") for name in sprites)
        objects = len(sprites) - enemies - sprites.count("CAPITANO")
        ui.draw_label(f"Nemici {enemies}     Oggetti {objects}     Piattaforme {len(level.get('platforms', []))}",
                      left + 12, top - 155, ui.MUTED, 9)
        if i in self.problems:
            ui.draw_label(" - ".join(self.problems[i])[:38], left + 12, bottom + 16, WARNING, 9, bold=True)
        elif has_win(level):
            ui.draw_label("Vittoria", left + 12, bottom + 16, GREEN, 9, bold=True)
        if i == self.start:
            ui.draw_box(left + 14, top - 32, 56, 18, (24, 92, 56, 255), GREEN, radius=4)
            ui.draw_label("INIZIO", left + 42, top - 23, ui.WHITE, 8.5, bold=True, anchor_x="center")

    def _link_points(self, source, target):
        """Punti della curva tra due riquadri."""
        (x1, y1), (x2, y2) = self.places[source], self.places[target]
        reach = abs(x2 - x1)
        if source == target:
            p = (x1 + 30, y1 - BOX_H / 2), (x1 + 50, y1 - BOX_H / 2 - 60), (x1 - 50, y1 - BOX_H / 2 - 60), (x1 - 30, y1 - BOX_H / 2)
        elif 0 < x2 - x1 <= BOX_W + GAP_X:
            # Colonna successiva: da destra a sinistra
            p = (x1 + BOX_W / 2, y1), (x1 + BOX_W / 2 + 60, y1), (x2 - BOX_W / 2 - 60, y2), (x2 - BOX_W / 2, y2)
        elif x2 > x1:
            # Salta delle colonne: passa sopra
            lift = 50 + reach * 0.12
            p = ((x1 + 40, y1 + BOX_H / 2), (x1 + 80, max(y1, y2) + BOX_H / 2 + lift),
                 (x2 - 80, max(y1, y2) + BOX_H / 2 + lift), (x2 - 40, y2 + BOX_H / 2))
        elif x2 == x1:
            side = BOX_W / 2
            p = (x1 - side, y1 - 20), (x1 - side - 50, y1 - 20), (x2 - side - 50, y2 + 20), (x2 - side, y2 + 20)
        else:
            # Torna indietro: passa sotto
            drop = 40 + reach * 0.12
            p = ((x1 - 40, y1 - BOX_H / 2), (x1 - 80, min(y1, y2) - BOX_H / 2 - drop),
                 (x2 + 80, min(y1, y2) - BOX_H / 2 - drop), (x2 + 40, y2 - BOX_H / 2))
        points = []
        for n in range(25):
            t = n / 24
            a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
            points.append((a * p[0][0] + b * p[1][0] + c * p[2][0] + d * p[3][0],
                           a * p[0][1] + b * p[1][1] + c * p[2][1] + d * p[3][1]))
        return points

    def _draw_link(self, source, target, alpha):
        forward = self.places[target][0] > self.places[source][0]
        color = (*(LINK if forward else LINK_BACK)[:3], alpha)
        points = self._link_points(source, target)
        (x, y), (px, py) = points[-1], points[-3]
        length = math.hypot(x - px, y - py) or 1
        ux, uy = (x - px) / length, (y - py) / length
        # La linea si ferma alla base della punta
        arcade.draw_line_strip([*points[:-1], (x - ux * 10, y - uy * 10)], color, 3 if alpha == 255 else 2)
        arcade.draw_triangle_filled(x, y, x - ux * 14 - uy * 7, y - uy * 14 + ux * 7,
                                    x - ux * 14 + uy * 7, y - uy * 14 - ux * 7, color)

    def _draw_bars(self, focus):
        w, h = self.window.width, self.window.height
        self.rects = []
        arcade.draw_lrbt_rectangle_filled(0, w, h - TOP_H, h, ui.SURFACE)
        arcade.draw_line(0, h - TOP_H, w, h - TOP_H, ui.BORDER, 1)
        y = h - TOP_H / 2
        width = ui.draw_label("Mappa dei livelli", 16, y, size=14, bold=True)
        count = len(LEVELS)
        ui.draw_label(f"{count} livelli" if count != 1 else "1 livello", 32 + width, y - 1, ui.MUTED, 10)
        if self.problems:
            text = f"{len(self.problems)} da controllare"
            ui.draw_label(text, 112 + width, y - 1, WARNING, 10, bold=True)
        x = w - 12
        for label, bw, action in (("Torna all'editor", 124, self.close), ("Adatta", 70, self.fit)):
            x -= bw
            hover = x <= self.mouse[0] <= x + bw and y - 15 <= self.mouse[1] <= y + 15
            ui.draw_box(x, y - 15, bw, 30, ui.HOVER if hover else ui.RAISED, ui.BORDER)
            ui.draw_label(label, x + bw / 2, y + 1, size=10, anchor_x="center")
            self.rects.append((x, y - 15, x + bw, y + 15, action))
            x -= 8

        arcade.draw_lrbt_rectangle_filled(0, w, 0, STATUS_H, ui.SURFACE)
        arcade.draw_line(0, STATUS_H, w, STATUS_H, ui.BORDER, 1)
        room = int((w - 24) / 6.6)
        help_text = "Doppio clic o Invio: apri     Trascina: sposta     Rotellina: zoom     Esc: torna"
        text = self._describe(focus)
        if len(text) + len(help_text) + 6 <= room:
            ui.draw_label(help_text, w - 12, STATUS_H / 2 + 1, ui.MUTED, 9, anchor_x="right")
        ui.draw_label(text if len(text) <= room else text[:room - 3] + "...", 12, STATUS_H / 2 + 1, ui.TEXT, 9)

    def _describe(self, i):
        """Uscite e ingressi di un livello, per la barra in basso."""
        def names(indexes):
            return ", ".join(LEVELS[n]["name"] for n in indexes) or "nessuno"

        exits = [f"{LEVELS[target]['name']} ({', '.join(sorted({config.EVENTS[e] for e in events}))})"
                 for (source, target), events in self.links.items() if source == i]
        parts = [LEVELS[i]["name"], f"Porta a: {', '.join(exits) or 'nessuno'}",
                 f"Si arriva da: {names(source for source, target in self.links if target == i)}"]
        return "     ".join(parts + self.problems.get(i, []))

    # --- Input ---

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse = (x, y)

    def on_mouse_leave(self, x, y):
        self.mouse = (-1, -1)

    def on_mouse_press(self, x, y, button, modifiers):
        self.mouse = (x, y)
        if button == arcade.MOUSE_BUTTON_LEFT:
            action = next((r[4] for r in self.rects if r[0] <= x <= r[2] and r[1] <= y <= r[3]), None)
            if action:
                action()
                return
        self._press = {"x": x, "y": y, "moved": False}
        index = self._box_at(x, y)
        if button != arcade.MOUSE_BUTTON_LEFT or index is None:
            return
        now = time.time()
        previous, clicked = self._last_click
        self._last_click = (index, now)
        self.selected = index
        if previous == index and now - clicked < 0.35:
            self.open_level(index)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self.mouse = (x, y)
        if self._press:
            if not self._press["moved"] and math.hypot(x - self._press["x"], y - self._press["y"]) < 4:
                return
            self._press["moved"] = True
            self.view_center = self.view_center[0] - dx / self.zoom, self.view_center[1] - dy / self.zoom

    def on_mouse_release(self, x, y, button, modifiers):
        self._press = None

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if scroll_y == 0:
            return
        # Resta fermo il punto sotto il mouse
        before = self._to_world(x, y)
        self.zoom = max(MIN_ZOOM, min(self.zoom * (1.15 if scroll_y > 0 else 1 / 1.15), MAX_ZOOM))
        after = self._to_world(x, y)
        self.view_center = self.view_center[0] + before[0] - after[0], self.view_center[1] + before[1] - after[1]

    def _move(self, dx, dy):
        """Seleziona il livello piu' vicino nella direzione della freccia."""
        x, y = self.places[self.selected]
        best = None
        for i, (cx, cy) in self.places.items():
            along = (cx - x) * dx + (cy - y) * dy
            aside = abs((cx - x) * dy) + abs((cy - y) * dx)
            if along > 1 and (best is None or along + aside * 2 < best[0]):
                best = along + aside * 2, i
        if best:
            self.selected = best[1]
            self._show_selected()

    def on_key_press(self, key, modifiers):
        arrows = {arcade.key.LEFT: (-1, 0), arcade.key.RIGHT: (1, 0), arcade.key.UP: (0, 1), arcade.key.DOWN: (0, -1)}
        if key == arcade.key.ESCAPE or (key == arcade.key.M and modifiers & arcade.key.MOD_CTRL):
            self.close()
        elif key in (arcade.key.ENTER, arcade.key.NUM_ENTER):
            self.open_level(self.selected)
        elif key == arcade.key.F:
            self.fit()
        elif key in arrows:
            self._move(*arrows[key])

    def on_close(self):
        # La conferma per le modifiche non salvate e' dell'editor
        if self.editor.is_dirty:
            self.window.show_view(self.editor)
            return self.editor.on_close()
        return None

    def on_show_view(self):
        # L'editor puo' aver lasciato il cursore di uno strumento
        self.window.set_mouse_cursor(self.window.get_system_mouse_cursor(self.window.CURSOR_DEFAULT))
