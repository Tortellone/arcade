"""Editor di livelli WYSIWYG per Capitano."""

import copy
import math
import os
import re
import time

import arcade
import arcade.gui

from . import config, logiche
from . import editor_ui as ui
from .meteorite import load_meteorite_textures
from .trap_fire import load_trap_fire_textures
from .config import (
    LEVELS, LOGICS,
    WINDOW_WIDTH, WINDOW_HEIGHT,
    _resolve_sprite_path,
    load_sprite_sheet,
    save_levels,
)

TOOLBAR_H = 52
STATUS_H = 28
PANEL_W = 300
PAD = 12
LIFT_MAX_SPEED = 20  # pixel per frame
TEXTURE_MIN = 10  # lato minimo di ogni ripetizione: sotto, le copie sarebbero migliaia

# Tipi di sfondo: (valore in settings.md, etichetta, proprieta' del livello con i file)
BACKGROUNDS = (
    ("parallax", "Parallasse", "parallaximages"),
    ("texture", "Texture", "backgroundtexture"),
    ("image", "Immagine", "backgroundimage"),
)
BACKGROUND_KEYS = {kind: key for kind, _, key in BACKGROUNDS}

MIN_ZOOM, MAX_ZOOM = 0.05, 5.0
SNAP = 10            # passo del magnete in pixel del livello
FEET_SNAP = 14       # distanza (a schermo) entro cui i piedi si appoggiano a una piattaforma
DRAG_THRESHOLD = 4   # pixel a schermo prima che un clic diventi uno spostamento
UNDO_LIMIT = 100
LAYER_BUTTONS = (
    ("back", "Secondo", "Sposta in secondo piano, dietro a ciò che sta al centro e in primo piano"),
    ("middle", "Centrale", "Sposta nel piano centrale, quello di partenza del Capitano e dei nemici"),
    ("front", "Primo", "Porta in primo piano, davanti a tutto il resto"),
)
ZONE_COLOR = (196, 132, 252)  # oggetti senza immagine

# (tool, etichetta, tasto) mostrati nel pannello
CHARACTER_TOOLS = (
    ("capitano", "Capitano", "5"),
    ("sergente", "Sergente", "6"),
    ("sniper", "Sniper", "0"),
    ("maresciallo", "Maresciallo", "M"),
    ("ufo", "UFO", "3"),
    ("carroarmato", "Carro armato", "7"),
)
OBJECT_TOOLS = (
    ("platform", "Piattaforma", "2"),
    ("ascensore", "Ascensore", "V"),
    ("oggetto", "Oggetto", "O"),
    ("portal", "Portale", "4"),
    ("porta", "Porta", "R"),
    ("meteorite", "Meteorite", "8"),
    ("anello", "Anello", "9"),
    ("trapfire", "TrapFire", "T"),
)
TOOL_LABELS = {tool: label for tool, label, _ in CHARACTER_TOOLS + OBJECT_TOOLS}
TOOL_KEYS = {
    getattr(arcade.key, f"KEY_{key}" if key.isdigit() else key): tool
    for tool, _, key in CHARACTER_TOOLS + OBJECT_TOOLS
}
TOOL_KEYS[arcade.key.KEY_1] = "select"

ARROWS = {
    arcade.key.LEFT: (-1, 0),
    arcade.key.RIGHT: (1, 0),
    arcade.key.UP: (0, 1),
    arcade.key.DOWN: (0, -1),
}

SHORTCUTS = (
    ("File", (
        ("Ctrl+S", "Salva tutti i livelli"),
        ("F5", "Salva e prova il livello"),
        ("Ctrl+M / Ctrl+L", "Mappa dei livelli / logiche"),
        ("Ctrl+O", "Apri un altro progetto"),
        ("Esc", "Annulla, deseleziona, esci"),
        ("F1", "Mostra questa guida"),
    )),
    ("Modifica", (
        ("Ctrl+Z / Ctrl+Y", "Annulla / ripeti"),
        ("Ctrl+C / Ctrl+V", "Copia / incolla"),
        ("Ctrl+D", "Duplica"),
        ("Canc", "Elimina"),
        ("E o doppio clic", "Proprietà dell'oggetto"),
        ("L", "Proprietà del livello"),
    )),
    ("Vista", (
        ("Rotellina, + / -", "Zoom"),
        ("Tasto destro o centrale", "Trascina la vista"),
        ("F", "Adatta livello / larghezza"),
        ("H / B", "Mostra o nasconde griglia / sfondo"),
        ("F11", "Schermo intero / finestra"),
        ("PagSu / PagGiù", "Cambia livello"),
    )),
    ("Oggetti", (
        ("1", "Seleziona"),
        ("0, 2 - 9, M, O, R, T, V", "Scegli cosa inserire"),
        ("Maiusc + clic", "Inserisci più copie"),
        ("Frecce", "Sposta di 10 px (Maiusc: 1)"),
        ("N", "Attiva o disattiva il magnete"),
        ("Alt", "Ignora il magnete"),
        ("A D / W S", "Larghezza / altezza"),
        ("Maiusc + angolo", "Proporzioni libere / fisse"),
        ("C / G", "Colore / livello di destinazione"),
        ("X / Y", "Flip orizzontale / verticale"),
        ("K", "Piano: secondo, centrale, primo"),
        ("P", "NPC: patrol / guard"),
    )),
)


class _Choice:
    """Campo a scelta fissa del popup (valore, etichetta): espone `text` come un campo di testo."""

    def __init__(self, options, value):
        self.text = value
        self.buttons = []
        for option, label in options:
            button = arcade.gui.UIFlatButton(text=label, width=80, height=28)
            button.on_click = lambda event, option=option: self.choose(option)
            self.buttons.append((option, button))
        self.choose(value)

    def choose(self, value):
        self.text = value
        for option, button in self.buttons:
            button.style = ui.BUTTON_PRIMARY if option == value else ui.BUTTON_SECONDARY
            button.trigger_full_render()


class _PickField:
    """Campo del popup che si sceglie da un elenco, come un livello: un pulsante che lo apre."""

    def __init__(self, name, on_click):
        self.button = arcade.gui.UIFlatButton(style=ui.BUTTON_SECONDARY)
        self.button.on_click = lambda event: on_click(self)
        self.set(name)

    def set(self, name):
        self.text = name
        label = name or "Scegli..."
        self.button.text = label if len(label) <= 27 else label[:25] + "..."


def _files_label(text, empty="scegli..."):
    """Descrizione breve dei file di uno sfondo o di una texture, uno per riga."""
    files = text.splitlines()
    if not files:
        return empty
    name = os.path.basename(files[0].replace("\\", "/"))
    return f"{name} (+{len(files) - 1})" if len(files) > 1 else name


class _ImageField:
    """Campo immagine del popup: un pulsante che apre la finestra di scelta.

    `kind` e' texture, image o parallax; `text` contiene i file, uno per riga.
    """

    def __init__(self, kind, path, on_click):
        self.kind = kind
        self.button = arcade.gui.UIFlatButton(style=ui.BUTTON_SECONDARY)
        self.button.on_click = lambda event: on_click(self)
        self.set(path)

    def set(self, path):
        self.text = path
        self.button.text = _files_label(path, "Scegli...")


class EditorView(arcade.View):
    """Vista editor per piazzare e modificare livelli."""

    def __init__(self):
        super().__init__()
        self.levels = LEVELS
        self.level = None
        self.current_level_idx = 0
        self.zoom = 1.0
        self.offset_x = 0.0
        self.offset_y = 0.0
        self._fit_whole = False

        # Strumento e selezione
        self.tool = "select"
        self.new_flips = {}  # flipx/flipy dell'oggetto da inserire
        self.selected_type = None
        self.selected_index = -1
        self.clipboard = None
        self.snap_enabled = True
        self.grid_visible = True
        self.background_visible = True

        # Mouse
        self.mouse = (-1, -1)
        self.dragging = False
        self.panning = False
        self.press_pos = None      # clic non ancora diventato uno spostamento
        self.drag_offset = (0, 0)
        self.resize_handle = None
        self.resize_anchor = None
        self.dragging_arrival = False  # si sposta l'arrivo dell'ascensore, non l'oggetto
        self.last_click_time = 0.0
        self.last_click_pos = (0, 0)
        self._cursor = None
        self._held_arrow = None
        self._held_time = 0.0

        # Finestre di dialogo
        self.popup_visible = False
        self.popup_mode = "object"  # "object", "level", "form" o "confirm"
        self._popup_submit = None   # funzione del tasto Invio
        self.popup_inputs = {}
        self.popup_initial = {}
        self.popup_labels = []
        self.popup_names = {}
        self.popup_rect = (0, 0, 0, 0)
        self.popup_title = ""
        self.popup_error = ""
        self._focus_pending = None
        self.help_visible = False
        self.picker = None  # finestra di scelta della texture, se aperta
        self.ui_manager = arcade.gui.UIManager()

        # Pannello: sezioni aperte, scorrimento, aree cliccabili del frame corrente
        self.accordion_expanded = {
            "npc": True, "oggetti": True, "selezionato": True, "livello": True,
        }
        self.panel_scroll_y = 0.0
        self.panel_content_h = 0.0
        self.toolbar_rects = []
        self.panel_rects = []

        self.platform_colors = [
            ("TRANSPARENT", (0, 0, 0, 0)),
            ("RED", arcade.color.RED),
            ("BLUE", arcade.color.BLUE),
            ("GREEN", arcade.color.GREEN),
            ("GRAY", arcade.color.GRAY),
            ("YELLOW", arcade.color.YELLOW),
            ("BLACK", arcade.color.BLACK),
            ("WHITE", arcade.color.WHITE),
        ]

        self._textures = {}
        self._object_textures = {}
        self._level_previews = {}
        self._portal_image = config.portal_image(config.PROJECT_FOLDER)
        self._door_image = config.door_image(config.PROJECT_FOLDER)
        self._file_textures = {}
        self._backgrounds = {}
        self._load_preview_textures()

        self.status_msg = ""
        self.status_error = False
        self.status_timer = 0.0

        # Cronologia: stati completi dei livelli, con il livello in cui e' avvenuta la modifica
        self._undo = []
        self._redo = []
        self._last_state = self._copy_state()
        self._saved_state = self._copy_state()

        self.load_level(0)

    # ------------------------------------------------------------------
    # Risorse
    # ------------------------------------------------------------------

    def _load_preview_textures(self):
        try:
            path = _resolve_sprite_path("sprite_capitano_idle")
            tex = load_sprite_sheet(path)
            self._textures["capitano"] = tex[0]
        except Exception:
            self._textures["capitano"] = None

        try:
            path = _resolve_sprite_path("sprite_ufo")
            tex = load_sprite_sheet(path)
            self._textures["ufo"] = tex[0]
        except Exception:
            self._textures["ufo"] = None

        self._textures["portal"] = self._object_texture(self._portal_image)
        self._textures["porta"] = self._object_texture(self._door_image)

        try:
            path = _resolve_sprite_path("sprite_sergente_idle")
            tex = load_sprite_sheet(path)
            self._textures["sergente"] = tex[0]
        except Exception:
            self._textures["sergente"] = None

        for name, base in (("carroarmato", "sprite_carroarmato_move"), ("anello", "sprite_ring")):
            try:
                path = _resolve_sprite_path(base)
                self._textures[name] = load_sprite_sheet(path)[0]
            except Exception:
                self._textures[name] = None

        for name in ("sniper", "maresciallo"):
            try:
                self._textures[name] = config.load_grounded_sheets(name, ("idle",))["idle"][0]
            except Exception:
                self._textures[name] = None

        try:
            self._textures["meteorite"] = load_meteorite_textures()[0]
        except Exception:
            self._textures["meteorite"] = None

        try:
            # A riposo si vede solo la griglia: qui si mostra la fiamma al massimo
            self._textures["trapfire"] = load_trap_fire_textures()[5]
        except Exception:
            self._textures["trapfire"] = None

    def _object_texture(self, image):
        """Primo fotogramma dell'immagine di un oggetto, o None se non c'e'."""
        if image not in self._object_textures:
            frames = config.load_object_frames(image)
            self._object_textures[image] = frames[0] if frames else None
        return self._object_textures[image]

    def _sprite_texture(self, sp):
        name = sp["name"].lower()
        return self._object_texture(sp.get("image")) if name == "oggetto" else self._textures.get(name)

    def _file_texture(self, path):
        """Texture di un file del progetto, o None se manca o non e' un'immagine."""
        if path not in self._file_textures:
            texture = None
            full_path = config.find_image(path)
            if full_path:
                try:
                    texture = arcade.load_texture(full_path)
                except Exception:
                    pass
            self._file_textures[path] = texture
        return self._file_textures[path]

    def _notify(self, message, error=False, seconds=2.5):
        self.status_msg = message
        self.status_error = error
        self.status_timer = seconds

    # ------------------------------------------------------------------
    # Livelli, vista e coordinate
    # ------------------------------------------------------------------

    def load_level(self, idx):
        self.current_level_idx = idx
        self.level = LEVELS[idx]
        self._deselect()
        self._fit_whole = False
        self.fit_view()

    def _change_level(self, step):
        idx = self.current_level_idx + step
        if 0 <= idx < len(LEVELS):
            self._commit()
            self.load_level(idx)

    def add_level(self):
        """Aggiunge in fondo un livello con lo sfondo di quello corrente, un pavimento, il Capitano e un portale.

        Il portale e' da collegare: nella mappa e' gia' un punto da trascinare verso un altro livello.
        """
        self._commit()
        portal = {"name": "OGGETTO", "x": WINDOW_WIDTH - 150.0, "y": 50.0, "image": self._portal_image,
                  "logic": self._model_logic("Portale")["name"]}
        portal["y"] += self._get_sprite_rect(portal)[3] / 2
        name = config.new_level_name(LEVELS)
        keys = ("backgroundtype", *BACKGROUND_KEYS.values(), "texturewidth", "textureheight")
        level = {key: copy.deepcopy(self.level[key]) for key in keys if key in self.level}
        level.update(
            name=name, width=WINDOW_WIDTH, height=WINDOW_HEIGHT,
            sprites=[{"name": "CAPITANO", "x": 100.0, "y": 50.0}, portal],
            platforms=[{"x": WINDOW_WIDTH / 2, "y": 50.0, "width": float(WINDOW_WIDTH), "height": 50.0,
                        "color": arcade.color.GRAY}],
        )
        LEVELS.append(level)
        config.assign_files(LEVELS, config.PROJECT_FOLDER)
        self.load_level(len(LEVELS) - 1)
        self._commit()
        self._notify(f"Creato {name}. Nella mappa (Ctrl+M) puoi collegarlo agli altri", seconds=5)

    def delete_level(self):
        """Elimina il livello corrente; il file viene spostato solo al salvataggio."""
        if len(LEVELS) < 2:
            self._notify("Un progetto deve avere almeno un livello", error=True)
            return
        self._commit()
        deleted, was_start = self.level["name"], self._is_start_level()
        del LEVELS[self.current_level_idx]
        # Un altro livello potrebbe prendere questo nome: i goto non devono finirci da soli
        broken = [level["name"] for level in LEVELS
                  if any(target and target.casefold() == deleted.casefold()
                         for _, _, target in config.level_links(level))]
        config.replace_goto(LEVELS, LOGICS, deleted, None)
        self._commit()
        self.load_level(min(self.current_level_idx, len(LEVELS) - 1))
        message = f"{deleted} eliminato. Ctrl+Z per ripristinarlo"
        if broken:
            message += f". Goto da ricollegare in: {', '.join(broken)}"
        if was_start:
            message += f". Ora il gioco parte da: {LEVELS[config.start_level_index()]['name']}"
        self._notify(message, seconds=8 if broken or was_start else 4)

    def _is_start_level(self):
        return config.start_level_index() == self.current_level_idx

    def _set_start_level(self):
        """Fa partire il gioco dal livello corrente."""
        for level in LEVELS:
            level.pop("start", None)
        self.level["start"] = True
        self._notify(f"Il gioco parte da: {self.level['name']}")

    def show_map(self):
        """Apre la mappa dei livelli; Esc o un doppio clic riportano qui."""
        from .map_view import MapView  # i due moduli si richiamano a vicenda

        self._commit()
        self._close_properties_popup()
        self._cursor = None  # la mappa reimposta il cursore
        self.window.show_view(MapView(self))

    def show_logics(self, logic=None):
        """Apre l'elenco delle logiche, o il grafo di una; Esc riporta qui."""
        from .logic_view import LogicListView, LogicView  # i due moduli si richiamano a vicenda

        self._commit()
        self._close_properties_popup()
        self._cursor = None
        self.window.show_view(LogicView(self, logic, back=self) if logic else LogicListView(self))

    def _size(self):
        if self.window:
            return self.window.width, self.window.height
        return WINDOW_WIDTH, WINDOW_HEIGHT

    def _panel_width(self, w):
        return max(200, min(PANEL_W, w - 20))

    def _canvas(self):
        """Area del livello a schermo: (sinistra, basso, destra, alto)."""
        w, h = self._size()
        return 0, STATUS_H, w - self._panel_width(w), h - TOOLBAR_H

    def _in_canvas(self, x, y):
        left, bottom, right, top = self._canvas()
        return left <= x < right and bottom <= y < top

    def fit_view(self, whole=False):
        """Inquadra la larghezza del livello partendo dal basso, o il livello intero."""
        left, bottom, right, top = self._canvas()
        level_w = self.level.get("width", 1920)
        level_h = self.level.get("height", 1080)
        margin = 24
        zoom = (right - left - 2 * margin) / level_w
        if whole:
            zoom = min(zoom, (top - bottom - 2 * margin) / level_h)
        self.zoom = max(MIN_ZOOM, min(zoom, 1.0))
        self.offset_x = level_w / 2 - (left + right) / 2 / self.zoom
        if whole or level_h * self.zoom <= top - bottom - 2 * margin:
            self.offset_y = level_h / 2 - (bottom + top) / 2 / self.zoom
        else:
            self.offset_y = -(bottom + margin) / self.zoom

    def _toggle_fit(self):
        self._fit_whole = not self._fit_whole
        self.fit_view(self._fit_whole)

    def _toggle_fullscreen(self):
        window = self.window
        if window.fullscreen:
            screen = window.screen
            width, height = int(screen.width * 0.8), int(screen.height * 0.8)
            window.set_fullscreen(False)
            window.set_size(width, height)
            window.set_location(screen.x + (screen.width - width) // 2, screen.y + (screen.height - height) // 2)
        else:
            window.set_fullscreen(True)
        self.fit_view(self._fit_whole)

    def _zoom_at(self, x, y, factor):
        """Cambia lo zoom tenendo fermo il punto del livello sotto (x, y)."""
        wx, wy = self.screen_to_world(x, y)
        self.zoom = max(MIN_ZOOM, min(self.zoom * factor, MAX_ZOOM))
        self.offset_x = wx - x / self.zoom
        self.offset_y = wy - y / self.zoom

    def screen_to_world(self, sx, sy):
        wx = sx / self.zoom + self.offset_x
        wy = sy / self.zoom + self.offset_y
        return wx, wy

    def world_to_screen(self, wx, wy):
        sx = (wx - self.offset_x) * self.zoom
        sy = (wy - self.offset_y) * self.zoom
        return sx, sy

    # ------------------------------------------------------------------
    # Cronologia e salvataggio
    # ------------------------------------------------------------------

    @staticmethod
    def _copy_state():
        """Livelli e logiche: la cronologia e' una sola."""
        return copy.deepcopy((LEVELS, LOGICS))

    @property
    def is_dirty(self):
        return (LEVELS, LOGICS) != self._saved_state

    @property
    def can_undo(self):
        return bool(self._undo) or (LEVELS, LOGICS) != self._last_state

    def _commit(self):
        """Registra nella cronologia le modifiche fatte dall'ultima chiamata."""
        if (LEVELS, LOGICS) != self._last_state:
            self._undo.append((self._last_state, self.current_level_idx))
            del self._undo[:-UNDO_LIMIT]
            self._redo.clear()
            self._last_state = self._copy_state()

    def undo(self):
        self._commit()
        self._restore(self._undo, self._redo, "Modifica annullata", "Niente da annullare")

    def redo(self):
        self._commit()
        self._restore(self._redo, self._undo, "Modifica ripetuta", "Niente da ripetere")

    def _restore(self, source, target, done, empty):
        if self.dragging:
            return
        if not source:
            self._notify(empty)
            return
        state, idx = source.pop()
        target.append((self._last_state, idx))
        LEVELS[:], LOGICS[:] = copy.deepcopy(state)
        self._last_state = state
        # Se la modifica ha aggiunto o tolto un livello, a quella posizione puo' essercene un altro o nessuno
        shown = min(idx, len(LEVELS) - 1)
        if shown != self.current_level_idx or LEVELS[shown].get("file") != self.level.get("file"):
            self.load_level(shown)
        self.level = LEVELS[shown]
        if self._get_selected_obj() is None:
            self._deselect()
        self._notify(done)

    def save_level(self):
        """Salva livelli e logiche. Restituisce False se la scrittura fallisce."""
        self._commit()
        try:
            converted = save_levels(LEVELS, LOGICS)
        except Exception as e:
            self._notify(f"Salvataggio non riuscito: {e}", error=True, seconds=6)
            return False
        self._saved_state = self._copy_state()
        if converted:
            objects = "Convertito un oggetto" if converted == 1 else f"Convertiti {converted} oggetti"
            self._notify(f"Salvato. {objects} in logiche: gli originali sono in eliminati/prima_delle_logiche", seconds=8)
        else:
            self._notify("Livelli salvati")
        return True

    def playtest(self):
        import subprocess
        import sys
        if not self.save_level():
            return
        try:
            # Processo separato, per non esaurire lo spazio nel texture atlas condiviso
            game_py = os.path.join(config.BASE_DIR, "game.py")
            subprocess.Popen([sys.executable, game_py, "--project", config.PROJECT_NAME,
                              "--level", str(self.current_level_idx)])
            if not self.status_msg.startswith("Salvato."):  # resta l'avviso sugli oggetti convertiti
                self._notify("Livelli salvati, avvio del gioco...")
        except Exception as e:
            self._notify(f"Avvio non riuscito: {e}", error=True, seconds=6)

    def request_exit(self):
        """Chiude l'editor, chiedendo conferma se ci sono modifiche non salvate."""
        self._request_leave(self.window.close)

    def choose_project(self):
        """Torna alla scelta del progetto, chiedendo conferma se ci sono modifiche non salvate."""
        self._request_leave(self._show_projects)

    def _show_projects(self):
        from .project_view import ProjectView  # i due moduli si richiamano a vicenda

        self._close_properties_popup()
        self._cursor = None  # la schermata dei progetti reimposta il cursore
        self.window.show_view(ProjectView(back=self))

    def _request_leave(self, leave):
        self._commit()
        if self.is_dirty:
            self._open_exit_popup(leave)
        else:
            leave()

    def on_close(self):
        # Pulsante di chiusura della finestra: True impedisce la chiusura immediata
        if self.is_dirty:
            if self.popup_mode != "confirm" or not self.popup_visible:
                self._open_exit_popup(self.window.close)
            return True
        return None

    # ------------------------------------------------------------------
    # Disegno del livello
    # ------------------------------------------------------------------

    def on_draw(self):
        self.clear(color=ui.CANVAS)
        w, h = self._size()

        self._draw_background()
        if self.grid_visible:
            self._draw_grid()
        for kind, i, item in config.draw_order(self.level):
            draw = self._draw_platform if kind == "platform" else self._draw_sprite
            draw(item, (kind, i) == (self.selected_type, self.selected_index))
        self._draw_level_name()
        if not self._modal:
            self._draw_ghost()
            self._draw_name_tag()

        # Barra e stato coprono le parti del pannello che scorrono fuori
        self._draw_panel(w, h)
        self._draw_toolbar(w, h)
        self._draw_status_bar(w)
        self._draw_toast()

        if self.popup_visible:
            self._draw_popup(w, h)
        if self.picker:
            self._draw_picker(w, h)
        elif self.help_visible:
            self._draw_help(w, h)

    def _level_rect(self):
        left, bottom = self.world_to_screen(0, 0)
        right, top = self.world_to_screen(self.level.get("width", 1920), self.level.get("height", 1080))
        return left, bottom, right, top

    def _draw_background(self):
        """Disegna lo sfondo come nel gioco, con un velo che fa risaltare gli oggetti."""
        left, bottom, right, top = self._level_rect()
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, ui.LEVEL_BG)
        kind = self.level.get("backgroundtype", "parallax")
        if not self.background_visible or kind not in BACKGROUND_KEYS:
            return
        drawn = False
        for index, path in enumerate(self._background_files(kind)):
            if kind == "texture":
                texture = self._file_texture(path)
                if texture:
                    block, block_w, block_h = config.tile_block(texture, *config.texture_size(self.level, texture))
                    self._draw_layer(block, 0, block_w, block_h)
                    drawn = True
                continue
            image = self._background_image(path)
            if image:
                texture, width = image
                # Nel gioco gli strati sono alti quanto lo schermo
                shift = self._parallax_shift(0.1 * (index + 1)) if kind == "parallax" else 0
                self._draw_layer(texture, shift, width, WINDOW_HEIGHT)
                drawn = True
        if drawn:
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (22, 24, 29, 90))
            self._mask_outside(left, bottom, right, top)

    def _background_image(self, path):
        if path not in self._backgrounds:
            file = config.find_image(path)
            self._backgrounds[path] = ui.background_image(file, os.path.getmtime(file)) if file else None
        return self._backgrounds[path]

    def _parallax_shift(self, speed):
        """Spostamento di uno strato quando la visuale del gioco parte dal bordo sinistro della vista."""
        camera = min(self.offset_x, self.level.get("width", 1920) - WINDOW_WIDTH)
        return max(0, camera) * (1 - speed)

    def _draw_layer(self, texture, shift, tile_w, tile_h):
        """Ripete uno strato su tutto il livello; `shift`, `tile_w` e `tile_h` sono in pixel del livello."""
        left, bottom, right, top = self._level_rect()
        view_l, view_b, view_r, view_t = self._canvas()
        tile_w, tile_h = tile_w * self.zoom, tile_h * self.zoom
        if tile_w < 2 or tile_h < 2:
            return
        x0 = left + (shift * self.zoom) % tile_w - tile_w
        first_x = max(0, math.floor((max(left, view_l) - x0) / tile_w))
        first_y = max(0, math.floor((view_b - bottom) / tile_h))
        y = bottom + first_y * tile_h
        while y < min(top, view_t):
            x = x0 + first_x * tile_w
            while x < min(right, view_r):
                arcade.draw_texture_rect(texture, arcade.LBWH(x, y, tile_w, tile_h))
                x += tile_w
            y += tile_h

    def _mask_outside(self, left, bottom, right, top):
        """Copre le parti di sfondo che escono dal livello."""
        w, h = self._size()
        for l, r, b, t in ((0, left, 0, h), (right, w, 0, h), (0, w, 0, bottom), (0, w, top, h)):
            if r > l and t > b:
                arcade.draw_lrbt_rectangle_filled(l, r, b, t, ui.CANVAS)

    def _draw_tiles(self, texture, left, bottom, right, top, tile_w, tile_h):
        """Ripete la texture nel rettangolo, disegnando solo le copie visibili."""
        view_l, view_b, view_r, view_t = self._canvas()
        # Copie sotto i 2 pixel: indistinguibili e troppo numerose, ne basta una
        if tile_w < 2 or tile_h < 2:
            tile_w, tile_h = right - left, top - bottom
        y = bottom + max(0, math.floor((view_b - bottom) / tile_h)) * tile_h
        while y < min(top, view_t):
            x = left + max(0, math.floor((view_l - left) / tile_w)) * tile_w
            while x < min(right, view_r):
                arcade.draw_texture_rect(
                    texture, arcade.LBWH(x, y, min(tile_w, right - x), min(tile_h, top - y)),
                )
                x += tile_w
            y += tile_h

    def _draw_grid(self):
        left, bottom, right, top = self._level_rect()
        level_w = self.level.get("width", 1920)
        level_h = self.level.get("height", 1080)
        # Con lo zoom ridotto restano solo le linee principali, ogni 500 px
        step = 100 if 100 * self.zoom >= 14 else 500
        minor, major = [], []
        for x in range(step, int(level_w), step):
            sx, _ = self.world_to_screen(x, 0)
            (major if x % 500 == 0 else minor).extend([(sx, bottom), (sx, top)])
        for y in range(step, int(level_h), step):
            _, sy = self.world_to_screen(0, y)
            (major if y % 500 == 0 else minor).extend([(left, sy), (right, sy)])
        if minor:
            arcade.draw_lines(minor, (255, 255, 255, 34), 1)
        if major:
            arcade.draw_lines(major, (255, 255, 255, 84), 1)
        arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, (120, 130, 152, 255), 2)

    def _platform_edges(self, pf):
        """(sinistra, basso, destra, alto) della piattaforma nel livello."""
        half = pf["width"] / 2
        return pf["x"] - half, pf["y"] - pf["height"], pf["x"] + half, pf["y"]

    def _arrival_edges(self, lift):
        """Bordi dell'ascensore al punto di arrivo."""
        return self._platform_edges({**lift, "x": lift["endx"], "y": lift["endy"]})

    def _draw_lift_path(self, lift, selected=False, label=True):
        """Percorso dell'ascensore, con la sagoma al punto di arrivo."""
        middle = lift["height"] / 2
        x1, y1 = self.world_to_screen(lift["x"], lift["y"] - middle)
        x2, y2 = self.world_to_screen(lift["endx"], lift["endy"] - middle)
        color = ui.ACCENT if selected else (225, 230, 240, 200)
        arcade.draw_line(x1, y1, x2, y2, (20, 22, 28, 200), 5)
        arcade.draw_line(x1, y1, x2, y2, color, 2)
        left, bottom, right, top = self._arrival_edges(lift)
        left, bottom = self.world_to_screen(left, bottom)
        right, top = self.world_to_screen(right, top)
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (*color[:3], 60))
        arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, color, 2 if selected else 1)
        length = math.hypot(x2 - x1, y2 - y1)
        if length > 40:
            # Freccia a meta' percorso, verso l'arrivo
            ux, uy = (x2 - x1) / length, (y2 - y1) / length
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            arcade.draw_triangle_filled(
                cx + ux * 9, cy + uy * 9, cx - ux * 6 - uy * 7, cy - uy * 6 + ux * 7,
                cx - ux * 6 + uy * 7, cy - uy * 6 - ux * 7, color,
            )
        if label and (selected or right - left >= 50):
            ui.draw_label("Arrivo", (left + right) / 2, top + 9, ui.WHITE, 9, anchor_x="center")

    def _draw_platform(self, pf, selected=False):
        if config.is_lift(pf):
            self._draw_lift_path(pf, selected)
        x1, y1, x2, y2 = self._platform_edges(pf)
        left, bottom = self.world_to_screen(x1, y1)
        right, top = self.world_to_screen(x2, y2)
        view_l, view_b, view_r, view_t = self._canvas()
        if right < view_l or left > view_r or top < view_b or bottom > view_t:
            return

        texture = self._file_texture(pf["texture"]) if pf.get("texture") else None
        if texture:
            tile_w, tile_h = config.texture_size(pf, texture)
            texture = config.flip_texture(texture, pf.get("flipx", False), pf.get("flipy", False))
            self._draw_tiles(texture, left, bottom, right, top, tile_w * self.zoom, tile_h * self.zoom)
        elif len(pf["color"]) == 4 and pf["color"][3] == 0:
            # Trasparente: nel gioco non si vede, qui basta un velo per trovarla
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (255, 255, 255, 36))
        else:
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, pf["color"])

        if selected:
            arcade.draw_lrbt_rectangle_outline(left - 1, right + 1, bottom - 1, top + 1, ui.ACCENT, 2)
            self._draw_handles(pf)
        else:
            # Il contorno distingue le distruttibili (arancione) e le decorazioni (azzurro)
            if pf.get("destructible"):
                outline = ((251, 146, 60, 230), 2)
            elif not config.is_solid(pf):
                outline = ((125, 211, 252, 200), 1)
            else:
                outline = ((255, 255, 255, 90), 1)
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, *outline)

    def _draw_handles(self, obj):
        for hx, hy in self._handles(obj).values():
            sx, sy = self.world_to_screen(hx, hy)
            ui.draw_box(sx - 5, sy - 5, 10, 10, ui.WHITE, ui.ACCENT, radius=2)

    def _get_sprite_rect(self, sp):
        """Restituisce (center_x, center_y, width, height) come nel gioco.

        Per i personaggi a terra e le trappole la y indica i piedi o la base, per gli altri il centro.
        """
        name = sp["name"].upper()
        default_w, default_h = self._get_sprite_default_dimensions(sp)
        w = sp.get("width") or default_w
        h = sp.get("height") or default_h
        cy = sp["y"] + h / 2 if name in config.FEET_ANCHORED_SPRITES else sp["y"]
        return sp["x"], cy, w, h

    def _draw_sprite(self, sp, selected=False, alpha=255):
        name = sp["name"].upper()
        cx, cy, w, h = self._get_sprite_rect(sp)
        sx, sy = self.world_to_screen(cx, cy)
        sw, sh = w * self.zoom, h * self.zoom
        texture = self._sprite_texture(sp)
        if name == "OGGETTO" and not texture:
            # Zona senza immagine: nel gioco non si vede
            box = sx - sw / 2, sx + sw / 2, sy - sh / 2, sy + sh / 2
            arcade.draw_lrbt_rectangle_filled(*box, (*ZONE_COLOR, 45))
            arcade.draw_lrbt_rectangle_outline(*box, (*ZONE_COLOR, 220), 2)
            ui.draw_label("Immagine mancante" if sp.get("image") else "Zona", sx, sy, ui.WHITE, 9, anchor_x="center")
        elif texture:
            texture = config.flip_frames([texture], sp.get("flipx"), sp.get("flipy"))[0]
            arcade.draw_texture_rect(texture, arcade.XYWH(sx, sy, sw, sh), alpha=alpha)
        else:
            arcade.draw_circle_filled(sx, sy, max(4, 20 * self.zoom), arcade.color.ORANGE)
        if selected:
            arcade.draw_lrbt_rectangle_outline(
                sx - sw / 2 - 2, sx + sw / 2 + 2, sy - sh / 2 - 2, sy + sh / 2 + 2, ui.ACCENT, 2,
            )
            if self.selected_type == "sprite":
                self._draw_handles(sp)
            if name == "UFO":
                # Raggio visivo dell'UFO
                radius = config.get_setting("ufo", "view_radius", 500.0)
                arcade.draw_circle_outline(sx, sy, radius * self.zoom, (250, 204, 21, 170), 2)

    def _draw_ghost(self):
        """Anteprima di cio' che verra' inserito, nella posizione finale."""
        if self.tool == "select" or self.dragging or self.panning or not self._in_canvas(*self.mouse):
            return
        x, y = self._snap_new(self.tool, *self.screen_to_world(*self.mouse))
        if self.tool == "ascensore":
            self._draw_lift_path(self._new_lift(x, y), selected=True)
        if self.tool in ("platform", "ascensore"):
            left, bottom = self.world_to_screen(x - 100, y - 20)
            right, top = self.world_to_screen(x + 100, y)
            arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (*(arcade.color.RED if self.tool == "platform" else arcade.color.GRAY)[:3], 130))
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, ui.ACCENT, 1)
        else:
            self._draw_sprite({**self._new_sprite(self.tool, x, y), **self.new_flips}, alpha=150)

    def _draw_level_name(self):
        """Nome del livello aperto, nell'angolo in alto a sinistra."""
        left, _, _, top = self._canvas()
        name = self.level["name"]
        width = 28 + len(name) * 9
        ui.draw_box(left + 12, top - 40, width, 28, (*ui.SURFACE[:3], 235), ui.BORDER, radius=6)
        ui.draw_label(name, left + 12 + width / 2, top - 25, size=12, bold=True, anchor_x="center")

    def _draw_name_tag(self):
        """Nome dello sprite sotto il mouse o selezionato."""
        sprites = self.level.get("sprites", [])
        index = self.selected_index if self.selected_type == "sprite" else -1
        if self.tool == "select" and not self.dragging and self._in_canvas(*self.mouse):
            found = self._pick_object(*self.screen_to_world(*self.mouse))
            if found and found[0] == "sprite":
                index = found[1]
        if not 0 <= index < len(sprites):
            return
        sp = sprites[index]
        cx, cy, _, h = self._get_sprite_rect(sp)
        sx, sy = self.world_to_screen(cx, cy + h / 2)
        text = TOOL_LABELS.get(sp["name"].lower(), sp["name"])
        logic = config.object_logic(sp)
        if logic:
            text += f" > {logic['name']}"
            targets = [target for item, _, target in config.level_links(self.level) if item is sp]
            text += "".join(f" > {target or '(da collegare)'}" for target in dict.fromkeys(targets))
        if self._is_guard(sp):
            text += " (guard)"
        width = 16 + len(text) * 7
        ui.draw_box(sx - width / 2, sy + 8, width, 20, (*ui.SURFACE[:3], 235), ui.BORDER, radius=4)
        ui.draw_label(text, sx, sy + 18, size=9, anchor_x="center")

    # ------------------------------------------------------------------
    # Disegno dell'interfaccia
    # ------------------------------------------------------------------

    @property
    def _modal(self):
        """True se una finestra di dialogo copre l'editor."""
        return self.popup_visible or self.help_visible or self.picker is not None

    def _hovering(self, x1, y1, x2, y2):
        if self._modal:
            return False
        return x1 <= self.mouse[0] <= x2 and y1 <= self.mouse[1] <= y2

    def _draw_button(self, rects, x, y, w, h, label, action, data=None, hint="", kind="normal", enabled=True):
        """Pulsante della barra o del pannello; kind: normal, active, success, danger."""
        hover = enabled and self._hovering(x, y, x + w, y + h)
        fill, border, text = {
            "normal": (ui.HOVER if hover else ui.RAISED, ui.BORDER, ui.TEXT),
            "active": (ui.ACCENT_DARK, ui.ACCENT, ui.WHITE),
            "primary": (ui.ACCENT, ui.ACCENT, ui.WHITE),
            "success": ((56, 184, 113, 255) if hover else ui.SUCCESS, None, ui.WHITE),
            "danger": (ui.DANGER if hover else ui.DANGER_DARK, ui.DANGER, ui.WHITE),
        }[kind]
        if not enabled:
            fill, border, text = ui.SURFACE, ui.RAISED, ui.DISABLED
        ui.draw_box(x, y, w, h, fill, border)
        ui.draw_label(label, x + w / 2, y + h / 2 + 1, text, 10, anchor_x="center")
        if enabled:
            rects.append((x, y, x + w, y + h, action, data, hint))

    def _draw_layer_buttons(self, x, y, w, obj):
        """Pulsanti dei tre piani; nell'icona il quadrato pieno indica la posizione dal fondo."""
        third = (w - 14) / 3
        for i, (layer, label, hint) in enumerate(LAYER_BUTTONS):
            active = config.layer_of(obj) == layer
            bx = x + i * (third + 7)
            self._draw_button(self.panel_rects, bx, y, third, 28, "", "layer", layer, hint + " (K)",
                              "active" if active else "normal")
            empty = ui.ACCENT_DARK if active else ui.RAISED
            for n in range(3):
                ui.draw_box(bx + 6 + n * 4, y + 14 - n * 4, 9, 9, ui.ACCENT if n == i else empty,
                            ui.WHITE if n == i else ui.MUTED, radius=2)
            ui.draw_label(label, bx + 27, y + 15, ui.WHITE if active else ui.TEXT, 9.5)

    def _draw_toolbar(self, w, h):
        self.toolbar_rects = rects = []
        base = h - TOOLBAR_H
        arcade.draw_lrbt_rectangle_filled(0, w, base, h, ui.SURFACE)
        arcade.draw_line(0, base, w, base, ui.BORDER, 1)
        y, bh = base + 11, 30
        x = PAD
        dirty = self.is_dirty
        can_undo = self.can_undo
        groups = (
            (("Seleziona", 78, "tool", "select", "Seleziona e sposta gli oggetti (1)",
              "active" if self.tool == "select" else "normal", True),),
            (("Annulla", 66, "undo", None, "Annulla l'ultima modifica (Ctrl+Z)", "normal", can_undo),
             ("Ripeti", 60, "redo", None, "Ripete la modifica annullata (Ctrl+Y)", "normal", bool(self._redo)),
             ("Duplica", 66, "duplicate", None, "Crea una copia dell'oggetto selezionato (Ctrl+D)", "normal",
              self._get_selected_obj() is not None and self._get_selected_obj().get("name", "").upper() != "CAPITANO")),
            (("Magnete", 68, "snap", None, "Allinea alla griglia di 10 px e appoggia i piedi alle piattaforme (N)",
              "active" if self.snap_enabled else "normal", True),
             ("Griglia", 62, "grid", None, "Mostra o nasconde la griglia (H)",
              "active" if self.grid_visible else "normal", True),
             ("Sfondo", 62, "background", None, "Mostra o nasconde lo sfondo del livello (B)",
              "active" if self.background_visible else "normal", True),
             ("Adatta", 60, "fit", None, "Inquadra il livello intero o la sua larghezza (F)", "normal", True)),
            (("Salva", 60, "save", None, "Salva tutti i livelli (Ctrl+S)", "primary" if dirty else "normal", True),
             ("Prova", 60, "playtest", None, "Salva e avvia il gioco da questo livello (F5)", "success", True)),
        )
        for g, group in enumerate(groups):
            if g:
                arcade.draw_line(x + 3, y + 4, x + 3, y + bh - 4, ui.BORDER, 1)
                x += 13
            for label, bw, action, data, hint, kind, enabled in group:
                self._draw_button(rects, x, y, bw, bh, label, action, data, hint, kind, enabled)
                x += bw + 6

        # A destra: scelta del livello, guida e uscita
        x = w - PAD - 48
        self._draw_button(rects, x, y, 48, bh, "Esci", "exit", hint="Chiude l'editor")
        x -= 36
        self._draw_button(rects, x, y, 30, bh, "?", "help", hint="Mostra le scorciatoie (F1)")
        x -= 42
        last = len(LEVELS) - 1
        self._draw_button(rects, x, y, 26, bh, ">", "level", 1, "Livello successivo (PagGiù)",
                          enabled=self.current_level_idx < last)
        ui.draw_label(f"{self.current_level_idx + 1} di {last + 1}", x - 52, y + bh / 2 + 1,
                      size=10, bold=True, anchor_x="center")
        self._draw_button(rects, x - 130, y, 26, bh, "<", "level", -1, "Livello precedente (PagSu)",
                          enabled=self.current_level_idx > 0)

    def _draw_status_bar(self, w):
        arcade.draw_lrbt_rectangle_filled(0, w, 0, STATUS_H, ui.SURFACE)
        arcade.draw_line(0, STATUS_H, w, STATUS_H, ui.BORDER, 1)
        mid = STATUS_H / 2 + 1
        ui.draw_label(self._hint(), PAD, mid, ui.MUTED, 9)
        parts = [f"Zoom {self.zoom * 100:.0f}%"]
        if self._in_canvas(*self.mouse):
            wx, wy = self.screen_to_world(*self.mouse)
            parts.insert(0, f"X {wx:.0f}   Y {wy:.0f}")
        parts.append("Modifiche non salvate" if self.is_dirty else "Tutto salvato")
        ui.draw_label("     ".join(parts), w - PAD, mid, ui.TEXT if self.is_dirty else ui.MUTED, 9, anchor_x="right")

    def _hint(self):
        """Suggerimento per cio' che si trova sotto il mouse o per lo strumento attivo."""
        target = self._ui_target(*self.mouse)
        if target and target[6] and not self._modal:
            return target[6]
        if self.tool != "select":
            flip = "" if self.tool in ("platform", "ascensore") else ", X / Y per il flip"
            return f"Clic per inserire: {TOOL_LABELS[self.tool]}. Maiusc+clic per inserirne più di uno{flip}, Esc per annullare"
        if self.selected_type == "platform" and config.is_lift(self._get_selected_obj() or {}):
            return "Trascina l'ascensore per spostarlo tutto, o la sagoma di arrivo per cambiare solo quella"
        if self.selected_type == "platform":
            return "Trascina per spostare, usa i quadratini per ridimensionare, doppio clic per le proprietà"
        if self.selected_type == "sprite":
            return "Trascina per spostare, doppio clic per le proprietà, Ctrl+D per duplicare"
        return "Clic su un oggetto per selezionarlo, trascina lo sfondo per spostare la vista"

    def _draw_toast(self):
        if self.status_timer <= 0 or not self.status_msg:
            return
        left, bottom, right, _ = self._canvas()
        width = min(right - left - 20, 40 + math.ceil(len(self.status_msg) / 4) * 28)
        x = (left + right - width) / 2
        fill, border = (ui.DANGER_DARK, ui.DANGER) if self.status_error else (ui.RAISED, ui.ACCENT)
        ui.draw_box(x, bottom + 16, width, 34, fill, border, radius=8)
        ui.draw_label(self.status_msg, x + width / 2, bottom + 34, size=11, anchor_x="center")

    def _draw_panel(self, w, h):
        """Pannello destro: oggetti da inserire, selezione e livello."""
        self.panel_rects = []
        panel_w = self._panel_width(w)
        left, top = w - panel_w, h - TOOLBAR_H
        arcade.draw_lrbt_rectangle_filled(left, w, 0, top, ui.SURFACE)
        arcade.draw_line(left, 0, left, top, ui.BORDER, 1)

        visible = top - STATUS_H
        self.panel_scroll_y = max(0, min(self.panel_scroll_y, self.panel_content_h - visible))
        x, bw = left + PAD, panel_w - 2 * PAD
        start = top - 10 + self.panel_scroll_y
        self._draw_field(x, start, bw, "Progetto", config.PROJECT_NAME, "projects", None,
                         "Clic per aprire o creare un altro progetto (Ctrl+O)")
        half = (bw - 7) / 2
        self._draw_button(self.panel_rects, x, start - 58, half, 28, "Mappa dei livelli", "map",
                          hint="Mostra tutti i livelli e come sono collegati (Ctrl+M)")
        self._draw_button(self.panel_rects, x + half + 7, start - 58, half, 28, "Logiche", "logics",
                          hint="Mostra le logiche che comandano gli oggetti (Ctrl+L)")
        y = self._draw_section(x, start - 66, bw, "NPC", "npc")
        if self.accordion_expanded["npc"]:
            y = self._draw_tiles_menu(x, y, bw, CHARACTER_TOOLS)
        y = self._draw_section(x, y, bw, "OGGETTI", "oggetti")
        if self.accordion_expanded["oggetti"]:
            y = self._draw_tiles_menu(x, y, bw, OBJECT_TOOLS)
        y = self._draw_section(x, y, bw, "SELEZIONE", "selezionato")
        if self.accordion_expanded["selezionato"]:
            y = self._draw_selection(x, y, bw)
        y = self._draw_section(x, y, bw, "LIVELLO", "livello")
        if self.accordion_expanded["livello"]:
            y = self._draw_level_info(x, y, bw)
        self.panel_content_h = start - y + 10

        if self.panel_content_h > visible:
            bar = max(30, visible * visible / self.panel_content_h)
            track = visible - bar - 4
            pos = self.panel_scroll_y / (self.panel_content_h - visible)
            ui.draw_box(w - 7, top - 2 - bar - track * pos, 4, bar, ui.DISABLED, radius=2)

    def _draw_section(self, x, y, w, title, tag):
        """Intestazione di una sezione richiudibile. Restituisce la y sotto di essa."""
        rect = (x, y - 24, x + w, y)
        color = ui.TEXT if self._hovering(*rect) else ui.MUTED
        cx, cy = x + 5, y - 12
        if self.accordion_expanded[tag]:
            arcade.draw_triangle_filled(cx - 4, cy + 2, cx + 4, cy + 2, cx, cy - 4, color)
        else:
            arcade.draw_triangle_filled(cx - 2, cy + 4, cx - 2, cy - 4, cx + 4, cy, color)
        width = ui.draw_label(title, x + 16, cy, color, 9, bold=True)
        arcade.draw_line(x + 26 + width, cy, x + w, cy, ui.BORDER, 1)
        self.panel_rects.append((*rect, "accordion", tag, "Apre o chiude la sezione"))
        return y - 30

    def _draw_tiles_menu(self, x, y, w, tools):
        """Riquadri con l'anteprima degli oggetti, tre per riga."""
        gap, columns, tile_h = 7, 3, 66
        tile_w = int((w - gap * (columns - 1)) / columns)
        for i, (tool, label, key) in enumerate(tools):
            tx = x + (i % columns) * (tile_w + gap)
            ty = y - (i // columns) * (tile_h + gap) - tile_h
            rect = (tx, ty, tx + tile_w, ty + tile_h)
            active = self.tool == tool
            fill = ui.ACCENT_DARK if active else ui.HOVER if self._hovering(*rect) else ui.RAISED
            ui.draw_box(tx, ty, tile_w, tile_h, fill, ui.ACCENT if active else ui.BORDER, radius=6)
            texture = self._textures.get(tool)
            cx, cy = tx + tile_w / 2, ty + 41
            if texture:
                scale = min((tile_w - 26) / texture.width, 40 / texture.height)
                arcade.draw_texture_rect(texture, arcade.XYWH(cx, cy, texture.width * scale, texture.height * scale))
            elif tool == "platform":
                ui.draw_box(cx - 24, cy - 5, 48, 10, arcade.color.RED, radius=2)
            elif tool == "oggetto":
                ui.draw_box(cx - 18, cy - 18, 36, 36, (*ZONE_COLOR, 60), (*ZONE_COLOR, 255), radius=4)
                ui.draw_label("!", cx, cy, ui.WHITE, 16, bold=True, anchor_x="center")
            elif tool == "ascensore":
                ui.draw_box(cx - 24, cy - 4, 48, 8, arcade.color.GRAY, radius=2)
                for side in (1, -1):
                    arcade.draw_triangle_filled(cx - 7, cy + side * 9, cx + 7, cy + side * 9, cx, cy + side * 17, ui.TEXT)
            ui.draw_label(label, cx, ty + 11, ui.WHITE if active else ui.TEXT, 8.5, anchor_x="center")
            ui.draw_label(key, tx + tile_w - 6, ty + tile_h - 10, ui.MUTED, 8, anchor_x="right")
            self.panel_rects.append((*rect, "tool", tool, f"Inserisci: {label} ({key})"))
        rows = math.ceil(len(tools) / columns)
        return y - rows * (tile_h + gap) - 5

    def _draw_field(self, x, y, w, label, value, action, data, hint, color=ui.TEXT):
        """Valore cliccabile: apre il popup su quel campo."""
        rect = (x, y - 24, x + w, y)
        ui.draw_box(x, y - 24, w, 24, ui.HOVER if self._hovering(*rect) else ui.RAISED, ui.BORDER, radius=4)
        ui.draw_label(label, x + 8, y - 11, ui.MUTED, 9)
        limit = max(4, int((w - 20 - len(label) * 7) / 6.5))
        value = str(value)
        if len(value) > limit:
            value = "..." + value[-(limit - 2):]
        ui.draw_label(value, x + w - 8, y - 11, color, 10, anchor_x="right")
        self.panel_rects.append((*rect, action, data, hint))

    def _draw_selection(self, x, y, w):
        obj = self._get_selected_obj()
        if obj is None:
            ui.draw_label("Nessun oggetto selezionato", x, y - 10, ui.DISABLED, 10)
            return y - 32
        platform = self.selected_type == "platform"
        lift = platform and config.is_lift(obj)
        name = "ascensore" if lift else "platform" if platform else obj["name"].lower()
        ui.draw_label(TOOL_LABELS.get(name, obj.get("name", "")), x, y - 9, size=12, bold=True)
        y -= 26

        if platform:
            width, height = obj["width"], obj["height"]
        else:
            _, _, width, height = self._get_sprite_rect(obj)
        half = (w - 7) / 2
        fields = [("X", obj["x"], "x"), ("Y", obj["y"], "y"), ("Larghezza", width, "width"), ("Altezza", height, "height")]
        if lift:
            fields[:2] = [
                ("Partenza X", obj["x"], "x"), ("Partenza Y", obj["y"], "y"),
                ("Arrivo X", obj["endx"], "endx"), ("Arrivo Y", obj["endy"], "endy"),
            ]
        for i, (label, value, key) in enumerate(fields):
            self._draw_field(x + (i % 2) * (half + 7), y - (i // 2) * 30, half, label, f"{value:.0f}",
                             "edit_field", key, "Clic per modificare il valore")
        y -= len(fields) // 2 * 30 + 2
        if lift:
            self._draw_field(x, y, w, "Velocità", f"{obj['speed']:g}", "edit_field", "speed",
                             "Pixel per frame: il Capitano cammina a 5. Clic per modificarla")
            y -= 32

        if platform:
            flags = [
                ("platform", "Platform", config.is_solid(obj),
                 "Solida: regge, blocca e ferma i proiettili. Se spento è solo una decorazione"),
                ("destructible", "Destructible", bool(obj.get("destructible")),
                 "Il Capitano può distruggerla con proiettili e granate"),
            ]
            if lift:
                flags.append(("auto", "Spola", obj.get("auto", True),
                              "Va avanti e indietro da solo. Se spento sta fermo finché la sua logica non lo comanda"))
            flag_w = (w - 7 * (len(flags) - 1)) / len(flags)
            for i, (key, label, active, hint) in enumerate(flags):
                self._draw_button(self.panel_rects, x + i * (flag_w + 7), y - 28, flag_w, 28, label,
                                  "platform_flag", key, hint, "active" if active else "normal")
            y -= 34
            if obj.get("destructible"):
                self._draw_field(x, y, w, "Colpi per distruggerla", str(obj.get("hits", 1)), "edit_field", "hits",
                                 "Clic per modificare il valore")
                y -= 32
            self._draw_field(x, y, w, "Texture", _files_label(obj.get("texture") or ""), "pick_texture", None,
                             "Clic per scegliere l'immagine da ripetere sulla piattaforma: ha la precedenza sul colore")
            y = self._draw_texture_size(x, y - 32, w, obj, obj.get("texture"), "edit_field")
            size, gap = 26, (w - 26 * len(self.platform_colors)) / (len(self.platform_colors) - 1)
            current = self._color_to_name(obj["color"])
            for i, (color_name, color) in enumerate(self.platform_colors):
                sx = x + i * (size + gap)
                chosen = color_name == current
                ui.draw_box(sx, y - size, size, size, color if color[-1] or len(color) == 3 else ui.SURFACE,
                            ui.ACCENT if chosen else ui.BORDER, radius=5)
                if color_name == "TRANSPARENT":
                    arcade.draw_line(sx + 6, y - size + 6, sx + size - 6, y - 6, ui.DANGER, 2)
                if chosen:
                    arcade.draw_lrbt_rectangle_outline(sx - 2, sx + size + 2, y - size - 2, y + 2, ui.ACCENT, 2)
                self.panel_rects.append((sx, y - size, sx + size, y, "color", color, f"Colore: {color_name} (C)"))
            y -= size + 10
        elif name == "oggetto":
            self._draw_field(x, y, w, "Immagine", _files_label(obj.get("image", ""), "nessuna (zona invisibile)"),
                             "pick_image", None, "Clic per scegliere l'immagine: se il nome finisce con _1x8 è animata")
            y -= 34
            if self._is_animated(obj.get("image")):
                on_event = obj.get("animation") == "event"
                for i, (value, label, hint) in enumerate((
                    ("loop", "Animazione continua", "L'animazione si ripete sempre, come in un portale"),
                    ("event", "Avviata dalla logica",
                     "Fermo sul primo fotogramma, finché un nodo Avvia sprite della logica non lo anima"),
                )):
                    self._draw_button(self.panel_rects, x + i * (half + 7), y - 28, half, 28, label, "animation", value,
                                      hint, "active" if on_event == (value == "event") else "normal")
                y -= 34

        elif self._is_ground_npc(obj):
            guard = self._is_guard(obj)
            for i, (behavior, hint) in enumerate((
                ("patrol", "Cammina sulla piattaforma e spara quando vede il Capitano (P)"),
                ("guard", "Sta fermo e si gira a intervalli; se vede il Capitano passa a Patrol (P)"),
            )):
                self._draw_button(self.panel_rects, x + i * (half + 7), y - 28, half, 28, behavior.capitalize(),
                                  "behavior", behavior, hint, "active" if guard == (behavior == "guard") else "normal")
            y -= 34
            if guard:
                self._draw_field(x, y, w, "Si gira ogni (secondi)", f"{config.guard_interval(obj):g}", "edit_field",
                                 "guardinterval", "Clic per modificare il valore")
                y -= 32
        if config.element_kind(obj):
            y = self._draw_object_logic(x, y, w, obj)

        # Senza texture una piattaforma e' un colore pieno: il flip non si vedrebbe
        can_flip = bool(obj.get("texture") if platform else name != "oggetto" or obj.get("image"))
        for i, (key, label, letter) in enumerate((("flipx", "Flip orizzontale", "X"), ("flipy", "Flip verticale", "Y"))):
            self._draw_button(self.panel_rects, x + i * (half + 7), y - 28, half, 28, label, "flip", key,
                              f"{label} ({letter})", "active" if obj.get(key) else "normal", can_flip)
        y -= 36

        if config.has_layer(obj):
            ui.draw_label("Piano", x, y - 7, ui.MUTED, 9)
            self._draw_layer_buttons(x, y - 46, w, obj)
            y -= 54

        third = (w - 14) / 3
        self._draw_button(self.panel_rects, x, y - 28, third, 28, "Modifica", "edit_object", hint="Tutte le proprietà (E)")
        self._draw_button(self.panel_rects, x + third + 7, y - 28, third, 28, "Duplica", "duplicate",
                          hint="Crea una copia (Ctrl+D)", enabled=name != "capitano")
        self._draw_button(self.panel_rects, x + 2 * (third + 7), y - 28, third, 28, "Elimina", "delete",
                          hint="Elimina l'oggetto (Canc)", kind="danger")
        return y - 42

    def _draw_object_logic(self, x, y, w, obj):
        """Logica dell'elemento selezionato, con i suoi parametri."""
        logic = config.object_logic(obj)
        name = obj.get("logic")
        self._draw_field(x, y, w, "Logica", f"{name} (non esiste)" if name and not logic else name or "nessuna",
                         "pick_logic", None, "Clic per scegliere una logica, o per crearne una nuova",
                         ui.WARNING if name and not logic else ui.TEXT)
        y -= 30
        if logic is None:
            return y - 4
        given = obj.get("params", {})
        values, used = logiche.param_values(logic, given), logiche.used_params(logic)
        for param in logic["params"]:
            value = values[param["name"]]
            picked = param["type"] in ("level", "image", "signal")
            wrong = (param in used if value is None else
                     param["type"] == "level" and config.level_index(value) is None or
                     param["type"] == "image" and config.find_image(value) is None)
            shown = value or "da completare"
            if value and not given.get(param["name"]):
                shown += " (predefinito)"
            self._draw_field(x, y, w, self._param_label(param), shown, "pick_param" if picked else "edit_field",
                             param["name"] if picked else f"p.{param['name']}",
                             f"Parametro di {logic['name']}: vale solo per questo elemento. Clic per cambiarlo",
                             ui.WARNING if wrong else ui.TEXT)
            y -= 30
        label = self._logic_action_label(logic)
        if label:
            self._draw_field(x, y, w, "Testo dell'azione", obj.get("actionlabel") or label, "edit_field", "actionlabel",
                             "Appare sulla testa del Capitano quando l'azione è disponibile")
            y -= 30
        others = len(config.logic_users(logic["name"])) - 1
        shared = f"la usano anche altri {others} elementi" if others > 1 else "la usa anche un altro elemento"
        half = (w - 7) / 2
        self._draw_button(self.panel_rects, x, y - 28, half, 28, "Modifica logica", "edit_logic",
                          hint=f"Apre il grafo: {shared if others else 'la usa solo questo elemento'}")
        self._draw_button(self.panel_rects, x + half + 7, y - 28, half, 28, "Duplica per questo", "copy_logic",
                          hint="Crea una copia della logica usata solo da questo elemento, per cambiarla senza toccare gli altri",
                          enabled=others > 0)
        y -= 34
        if others:
            ui.draw_label(shared.capitalize(), x, y - 6, ui.MUTED, 9)
            y -= 18
        ignored = logiche.unsupported(logic, config.element_kind(obj))
        if ignored:
            ui.draw_label("Nodi senza effetto qui:", x, y - 6, ui.WARNING, 9, bold=True)
            y -= 18
        for label in ignored:
            ui.draw_label(f"  {label}", x, y - 6, ui.WARNING, 9)
            y -= 16
        return y - 4

    @staticmethod
    def _param_label(param):
        return param["name"].replace("_", " ").capitalize()

    @staticmethod
    def _logic_action_label(logic):
        """Testo del primo tasto azione della logica, o None se non parte mai con quello."""
        starts = [logiche.find_node(logic, node_id) for node_id in logiche.start_ids(logic)]
        node = next((node for node in starts if node["type"] == "action"), None)
        return node and (node["props"].get("label") or "Usa")

    def _draw_level_info(self, x, y, w):
        level = self.level
        half = (w - 7) / 2
        self._draw_button(self.panel_rects, x, y - 28, half, 28, "Nuovo livello", "add_level",
                          hint="Aggiunge un livello in fondo, con lo sfondo di questo")
        self._draw_button(self.panel_rects, x + half + 7, y - 28, half, 28, "Elimina livello", "delete_level",
                          hint="Elimina il livello corrente (Ctrl+Z lo ripristina)", kind="danger",
                          enabled=len(LEVELS) > 1)
        y -= 36
        hint = "Clic per modificare il livello (L)"
        self._draw_field(x, y, w, "Nome", level["name"], "edit_level", "name", hint)
        y -= 32
        start = self._is_start_level()
        self._draw_button(self.panel_rects, x, y - 28, w, 28,
                          "Il gioco parte da qui" if start else "Imposta come livello iniziale", "set_start",
                          hint="Il livello da cui parte il gioco. Prova avvia sempre quello aperto",
                          kind="active" if start else "normal")
        y -= 36
        fields = (
            ("Larghezza", int(level.get("width", 1920)), "width"),
            ("Altezza", int(level.get("height", 1080)), "height"),
        )
        for i, (label, value, key) in enumerate(fields):
            self._draw_field(x + (i % 2) * (half + 7), y - (i // 2) * 30, half, label, value, "edit_level", key, hint)
        y -= 34

        ui.draw_label("Sfondo", x, y - 9, ui.MUTED, 9)
        y -= 22
        current = level.get("backgroundtype", "parallax")
        third = (w - 14) / 3
        for i, (kind, label, _) in enumerate(BACKGROUNDS):
            self._draw_button(self.panel_rects, x + i * (third + 7), y - 28, third, 28, label, "background_type", kind,
                              f"Usa come sfondo: {label.lower()}", "active" if kind == current else "normal")
        y -= 35
        if current in BACKGROUND_KEYS:
            hint = "Clic per scegliere la prima immagine: le altre della serie vengono aggiunte da sole"
            self._draw_field(x, y, w, "File", _files_label("\n".join(self._background_files(current))),
                             "pick_background", None, hint if current == "parallax" else "Clic per scegliere l'immagine")
        y -= 34
        if current == "texture":
            y = self._draw_texture_size(x, y, w, level, level.get("backgroundtexture"), "edit_level")
        return y

    def _draw_texture_size(self, x, y, w, owner, path, action):
        """Dimensioni della texture di una piattaforma o del livello, con il ripristino."""
        texture = self._file_texture(path) if path else None
        if texture is None:
            return y
        width, height = config.texture_size(owner, texture)
        half = (w - 7) / 2
        hint = "Clic per cambiare le dimensioni di ogni ripetizione della texture"
        self._draw_field(x, y, half, "Largh. texture", f"{width:.0f}", action, "texturewidth", hint)
        self._draw_field(x + half + 7, y, half, "Alt. texture", f"{height:.0f}", action, "textureheight", hint)
        y -= 30
        self._draw_button(self.panel_rects, x, y - 28, w, 28,
                          f"Dimensioni originali ({texture.width} x {texture.height})", "reset_texture", owner,
                          "Riporta la texture alle dimensioni dell'immagine",
                          enabled=(width, height) != (texture.width, texture.height))
        return y - 36

    # ------------------------------------------------------------------
    # Selezione e oggetti
    # ------------------------------------------------------------------

    def _color_to_name(self, color):
        if isinstance(color, tuple) and len(color) == 4 and color[3] == 0:
            return "TRANSPARENT"
        for name, val in self.platform_colors:
            if isinstance(val, tuple) and isinstance(color, tuple):
                if val == color:
                    return name
            elif hasattr(val, "__len__") and hasattr(color, "__len__"):
                if tuple(val[:3]) == tuple(color[:3]):
                    return name
        return "CUSTOM"

    def _get_selected_obj(self):
        if self.selected_type == "platform":
            platforms = self.level.get("platforms", [])
            if 0 <= self.selected_index < len(platforms):
                return platforms[self.selected_index]
        elif self.selected_type == "sprite":
            sprites = self.level.get("sprites", [])
            if 0 <= self.selected_index < len(sprites):
                return sprites[self.selected_index]
        return None

    def _select(self, kind, index):
        self.selected_type = kind
        self.selected_index = index

    def _deselect(self):
        self._select(None, -1)

    def _is_object(self, obj):
        return self.selected_type == "sprite" and obj["name"].upper() == "OGGETTO"

    def _selected_edges(self, obj):
        """(sinistra, basso, destra, alto) dell'elemento selezionato."""
        if self.selected_type == "platform":
            return self._platform_edges(obj)
        cx, cy, w, h = self._get_sprite_rect(obj)
        return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2

    def _handles(self, obj):
        """Maniglie di ridimensionamento {nome: (x, y)}; nel nome t/b/l/r = lati mossi."""
        x1, y1, x2, y2 = self._selected_edges(obj)
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        handles = {"tl": (x1, y2), "tr": (x2, y2), "bl": (x1, y1), "br": (x2, y1)}
        # Quelle a meta' lato solo se c'e' spazio per afferrare anche la piattaforma
        if (y2 - y1) * self.zoom >= 44:
            handles.update(l=(x1, cy), r=(x2, cy))
        if (x2 - x1) * self.zoom >= 60 and (y2 - y1) * self.zoom >= 30:
            handles.update(t=(cx, y2), b=(cx, y1))
        return handles

    def _pick_handle(self, wx, wy):
        """Nome della maniglia dell'elemento selezionato sotto il punto, o None."""
        obj = self._get_selected_obj()
        if obj is None:
            return None
        if self.selected_type == "sprite":
            # Il centro serve a spostarlo, anche quando e' piccolo sullo schermo
            cx, cy, w, h = self._get_sprite_rect(obj)
            if abs(wx - cx) < w / 4 and abs(wy - cy) < h / 4:
                return None
        tolerance = 10 / self.zoom
        name, (hx, hy) = min(
            self._handles(obj).items(),
            key=lambda item: math.hypot(wx - item[1][0], wy - item[1][1]),
        )
        return name if math.hypot(wx - hx, wy - hy) <= tolerance else None

    def _pick_object(self, wx, wy):
        # Ordine inverso a quello di disegno: vince l'oggetto visibile in primo piano
        for kind, i, pf in reversed(config.draw_order(self.level)):
            if kind == "sprite":
                cx, cy, w, h = self._get_sprite_rect(pf)
                if abs(cx - wx) <= w / 2 and abs(cy - wy) <= h / 2:
                    return ("sprite", i)
                continue
            half_w = pf["width"] / 2
            half_h = pf["height"] / 2
            cy = pf["y"] - half_h
            if abs(pf["x"] - wx) <= half_w + 5 and abs(cy - wy) <= half_h + 5:
                return ("platform", i)
            if self._on_arrival(pf, wx, wy):
                return ("platform", i)
        return None

    def _on_arrival(self, obj, wx, wy):
        """True se il punto e' sulla sagoma di arrivo di un ascensore, e non sull'ascensore."""
        if not config.is_lift(obj):
            return False
        def inside(rect):
            return rect[0] - 5 <= wx <= rect[2] + 5 and rect[1] - 5 <= wy <= rect[3] + 5
        return inside(self._arrival_edges(obj)) and not inside(self._platform_edges(obj))

    def _move_object(self, obj, x, y):
        """Sposta un oggetto; l'ascensore porta con se' il punto di arrivo."""
        if config.is_lift(obj):
            obj["endx"] += x - obj["x"]
            obj["endy"] += y - obj["y"]
        obj["x"], obj["y"] = x, y

    def _snap_step(self, value):
        return round(value / SNAP) * SNAP

    def _snap_feet(self, x, y, half_width, ignore=None):
        """Quota della piattaforma vicina ai piedi, o la griglia se non ce n'e' una."""
        best = None
        for pf in self.level.get("platforms", []):
            if pf is ignore or not config.is_solid(pf):
                continue
            left, _, right, top = self._platform_edges(pf)
            distance = abs(top - y)
            if left < x + half_width and right > x - half_width and distance * self.zoom <= FEET_SNAP:
                if best is None or distance < abs(best - y):
                    best = top
        return self._snap_step(y) if best is None else best

    def _snap_position(self, kind, obj, x, y):
        """Posizione dell'oggetto dopo il magnete."""
        if not self.snap_enabled:
            return x, y
        if kind == "platform":
            # Si allineano il bordo sinistro e quello superiore
            half = obj["width"] / 2
            x = self._snap_step(x - half) + half
            if config.is_lift(obj):
                # Al livello delle piattaforme accanto, cosi' si sale e si scende a piedi
                return x, self._snap_feet(x, y, half + 60, ignore=obj)
            return x, self._snap_step(y)
        if obj["name"].upper() in config.FEET_ANCHORED_SPRITES:
            _, _, width, _ = self._get_sprite_rect(obj)
            return self._snap_step(x), self._snap_feet(x, y, width / 2)
        if obj["name"].upper() == "OGGETTO":
            # La y e' il centro, ma e' la base ad appoggiarsi
            _, _, width, height = self._get_sprite_rect(obj)
            return self._snap_step(x), self._snap_feet(x, y - height / 2, width / 2) + height / 2
        return self._snap_step(x), self._snap_step(y)

    def _snap_new(self, tool, x, y):
        if tool == "platform":
            return self._snap_position("platform", {"width": 200}, x, y)
        if tool == "ascensore":
            return self._snap_position("platform", self._new_lift(x, y), x, y)
        return self._snap_position("sprite", self._new_sprite(tool, x, y), x, y)

    def _new_sprite(self, tool, x, y):
        """Sprite creato da uno strumento. Portale e porta sono oggetti gia' pronti, verso il livello successivo."""
        if tool == "portal":
            return {"name": "OGGETTO", "x": x, "y": y, "image": self._portal_image}
        if tool == "porta":
            return {"name": "OGGETTO", "x": x, "y": y, "image": self._door_image, "animation": "event"}
        return {"name": tool.upper(), "x": x, "y": y}

    @staticmethod
    def _model_logic(name):
        """Logica del progetto con il nome di un modello; se manca la aggiunge."""
        return logiche.find(name, LOGICS) or config.add_logic(logiche.from_template(name, LOGICS))

    @staticmethod
    def _new_lift(x, y):
        return {
            "x": x, "y": y, "endx": x, "endy": y + 200, "speed": config.LIFT_DEFAULT_SPEED,
            "width": 200, "height": 20, "color": arcade.color.GRAY,
        }

    def _set_tool(self, tool):
        """Cambia strumento; il flip scelto per l'inserimento riparte da capo."""
        self.tool = tool
        self.new_flips = {}
        if tool == "capitano":
            # Inserirlo sposta quello gia' presente, che conserva il suo verso
            for sp in self.level.get("sprites", []):
                if sp["name"].upper() == "CAPITANO":
                    self.new_flips = {key: True for key in config.FLIP_KEYS if sp.get(key)}

    @staticmethod
    def _set_flip(owner, key, active):
        if active:
            owner[key] = True
        else:
            owner.pop(key, None)

    @staticmethod
    def _is_ground_npc(obj):
        return obj.get("name", "").upper() in config.GROUND_NPCS

    def _is_guard(self, obj):
        return self._is_ground_npc(obj) and obj.get("behavior") == "guard"

    @staticmethod
    def _set_behavior(obj, behavior):
        """Imposta il comportamento di un NPC; quello predefinito non si scrive."""
        if behavior == config.BEHAVIORS[0]:
            obj.pop("behavior", None)
        else:
            obj["behavior"] = behavior

    @staticmethod
    def _is_animated(image):
        """True se il nome dell'immagine indica piu' fotogrammi, come in porta_1x10.png."""
        grid = re.search(r"_(\d+)x(\d+)\.\w+$", image or "", re.IGNORECASE)
        return bool(grid) and int(grid[1]) * int(grid[2]) > 1

    @staticmethod
    def _set_animation(obj, value):
        """Quando si anima un oggetto; l'animazione continua e' predefinita e non si scrive."""
        if value == "event":
            obj["animation"] = value
        else:
            obj.pop("animation", None)

    def _set_layer(self, obj, layer):
        config.set_layer(obj, layer)
        self._notify({"back": "In secondo piano", "middle": "Nel piano centrale", "front": "In primo piano"}[layer])

    @staticmethod
    def _toggle_platform_flag(obj, key):
        """Inverte platform o destructible; i valori predefiniti non si scrivono."""
        if key in obj:
            del obj[key]
        else:
            obj[key] = key == "destructible"

    def _toggle_flip(self, key):
        """Inverte il flip dell'oggetto da inserire o, senza strumento attivo, di quello selezionato."""
        if self.tool != "select":
            if self.tool not in ("platform", "ascensore"):
                self._set_flip(self.new_flips, key, not self.new_flips.get(key))
            return
        obj = self._get_selected_obj()
        if obj is None:
            return
        if self.selected_type == "platform" and not obj.get("texture"):
            self._notify("Il flip vale solo per le piattaforme con una texture")
            return
        if obj.get("name", "").upper() == "OGGETTO" and not obj.get("image"):
            self._notify("Il flip vale solo per gli oggetti con un'immagine")
            return
        self._set_flip(obj, key, not obj.get(key))

    def _create_object_at(self, wx, wy, tool):
        if tool in ("platform", "ascensore"):
            _, color_val = self.platform_colors[1]  # RED default
            new_pf = {"x": wx, "y": wy, "width": 200, "height": 20, "color": color_val}
            if tool == "ascensore":
                new_pf = self._new_lift(wx, wy)
            self.level.setdefault("platforms", []).append(new_pf)
            self.selected_type = "platform"
            self.selected_index = len(self.level["platforms"]) - 1
        elif tool == "capitano":
            sprites = self.level.setdefault("sprites", [])
            for i, sp in enumerate(sprites):
                if sp["name"].upper() == "CAPITANO":
                    sp["x"] = wx
                    sp["y"] = wy
                    self.selected_type = "sprite"
                    self.selected_index = i
                    return
            new_sp = {"name": "CAPITANO", "x": wx, "y": wy}
            sprites.append(new_sp)
            self.selected_type = "sprite"
            self.selected_index = len(sprites) - 1
        else:
            sprite = self._new_sprite(tool, wx, wy)
            if tool in ("portal", "porta"):
                logic = self._model_logic(TOOL_LABELS[tool])
                sprite["logic"] = logic["name"]
                param = next((param for param in logic["params"] if param["type"] == "level"), None)
                if param:
                    config.set_param(sprite, param["name"],
                                     LEVELS[(self.current_level_idx + 1) % len(LEVELS)]["name"])
            self.level.setdefault("sprites", []).append(sprite)
            self.selected_type = "sprite"
            self.selected_index = len(self.level["sprites"]) - 1
            if tool == "oggetto":
                self._notify("Scegli immagine e logica dell'oggetto nel pannello, in SELEZIONE", seconds=5)

    def _cycle_platform_color(self, obj):
        names = [name for name, _ in self.platform_colors]
        current = self._color_to_name(obj["color"])
        index = names.index(current) + 1 if current in names else 0
        name, obj["color"] = self.platform_colors[index % len(names)]
        self._notify(f"Colore: {name}")

    def _cycle_goto(self, obj):
        """Passa al livello successivo dell'elenco il primo parametro dell'oggetto che ne indica uno."""
        logic = config.object_logic(obj)
        param = logic and next((param for param in logic["params"] if param["type"] == "level"), None)
        if param:
            index = config.level_index(logiche.param_values(logic, obj.get("params", {}))[param["name"]])
            target = LEVELS[0 if index is None else (index + 1) % len(LEVELS)]["name"]
            config.set_param(obj, param["name"], target)
            self._notify(f"{self._param_label(param)}: {target}")

    def delete_selected(self):
        if self._get_selected_obj() is None:
            return
        key = "platforms" if self.selected_type == "platform" else "sprites"
        del self.level[key][self.selected_index]
        self._deselect()
        self._commit()
        self._notify("Oggetto eliminato. Ctrl+Z per ripristinarlo")

    def _add_copy(self, kind, obj):
        """Aggiunge una copia gia' posizionata e la seleziona."""
        items = self.level.setdefault("platforms" if kind == "platform" else "sprites", [])
        items.append(obj)
        self._select(kind, len(items) - 1)
        self._commit()

    def _can_copy(self, obj):
        if obj.get("name", "").upper() == "CAPITANO":
            self._notify("Il Capitano può esserci una sola volta per livello", error=True)
            return False
        return True

    def duplicate_selected(self):
        obj = self._get_selected_obj()
        if obj is None or not self._can_copy(obj):
            return
        new = copy.deepcopy(obj)
        if self.selected_type == "platform":
            self._move_object(new, new["x"] + 30, new["y"] + 30)
        else:
            # Accanto all'originale, alla stessa quota
            new["x"] += self._get_sprite_rect(obj)[2]
        self._add_copy(self.selected_type, new)
        self._notify("Oggetto duplicato")

    def copy_selected(self):
        obj = self._get_selected_obj()
        if obj is not None and self._can_copy(obj):
            self.clipboard = (self.selected_type, copy.deepcopy(obj))
            self._notify("Copiato. Ctrl+V per incollarlo sotto il mouse")

    def paste(self):
        if self.clipboard is None:
            self._notify("Niente da incollare")
            return
        kind, obj = self.clipboard
        new = copy.deepcopy(obj)
        if self._in_canvas(*self.mouse):
            x, y = self.screen_to_world(*self.mouse)
        else:
            left, bottom, right, top = self._canvas()
            x, y = self.screen_to_world((left + right) / 2, (bottom + top) / 2)
        self._move_object(new, *self._snap_position(kind, new, x, y))
        self._add_copy(kind, new)

    # ------------------------------------------------------------------
    # Mouse
    # ------------------------------------------------------------------

    def _ui_target(self, x, y):
        """Elemento dell'interfaccia sotto il mouse, o None."""
        _, h = self._size()
        if y >= h - TOOLBAR_H:
            rects = self.toolbar_rects
        elif y > STATUS_H:
            rects = self.panel_rects
        else:
            return None
        return next((r for r in rects if r[0] <= x <= r[2] and r[1] <= y <= r[3]), None)

    def _run_action(self, action, data):
        if action == "tool":
            self._set_tool(data)
        elif action == "flip":
            self._toggle_flip(data)
        elif action == "behavior":
            self._set_behavior(self._get_selected_obj(), data)
        elif action == "animation":
            self._set_animation(self._get_selected_obj(), data)
        elif action == "layer":
            self._set_layer(self._get_selected_obj(), data)
        elif action == "platform_flag":
            self._toggle_platform_flag(self._get_selected_obj(), data)
        elif action == "accordion":
            self.accordion_expanded[data] = not self.accordion_expanded[data]
        elif action == "level":
            self._change_level(data)
        elif action == "snap":
            self.snap_enabled = not self.snap_enabled
            self._notify("Magnete attivo" if self.snap_enabled else "Magnete disattivato")
        elif action == "grid":
            self.grid_visible = not self.grid_visible
        elif action == "background":
            self.background_visible = not self.background_visible
        elif action == "background_type":
            self._choose_background(data)
        elif action == "pick_background":
            self._pick_background(self.level.get("backgroundtype", "parallax"))
        elif action == "edit_field":
            self._open_properties_popup(data)
        elif action == "pick_texture":
            self._pick_object_texture()
        elif action == "reset_texture":
            self._clear_texture_size(data)
            self._commit()
        elif action == "edit_level":
            self._open_level_properties_popup(data)
        elif action == "color":
            self._get_selected_obj()["color"] = data
        elif action == "pick_image":
            self._pick_object_image()
        elif action == "pick_logic":
            self._pick_object_logic()
        elif action == "pick_param":
            self._pick_object_param(data)
        elif action == "edit_logic":
            self.show_logics(config.object_logic(self._get_selected_obj()))
        elif action == "copy_logic":
            self._copy_object_logic()
        elif action == "help":
            self.help_visible = True
        else:
            {
                "fullscreen": self._toggle_fullscreen,
                "undo": self.undo, "redo": self.redo, "fit": self._toggle_fit,
                "save": self.save_level, "playtest": self.playtest, "exit": self.request_exit,
                "projects": self.choose_project, "map": self.show_map, "logics": self.show_logics,
                "set_start": self._set_start_level,
                "add_level": self.add_level, "delete_level": self.delete_level,
                "edit_object": self._open_properties_popup,
                "duplicate": self.duplicate_selected, "delete": self.delete_selected,
            }[action]()

    def on_mouse_press(self, x, y, button, modifiers):
        self.mouse = (x, y)
        if self.picker:
            self._picker_click(x, y, button)
            return
        if self.popup_visible or self.dragging or self.panning:
            return
        if self.help_visible:
            self.help_visible = False
            return
        if not self._in_canvas(x, y):
            target = self._ui_target(x, y)
            if target and button == arcade.MOUSE_BUTTON_LEFT:
                self._run_action(target[4], target[5])
                self._commit()
            return
        if button != arcade.MOUSE_BUTTON_LEFT:
            self.panning = True
            return

        wx, wy = self.screen_to_world(x, y)
        if self.tool != "select":
            if not modifiers & arcade.key.MOD_ALT:
                wx, wy = self._snap_new(self.tool, wx, wy)
            self._create_object_at(wx, wy, self.tool)
            if self.selected_type == "sprite":
                for key in config.FLIP_KEYS:
                    self._set_flip(self._get_selected_obj(), key, self.new_flips.get(key))
            if not modifiers & arcade.key.MOD_SHIFT:
                self._set_tool("select")
            self._start_drag(x, y)
            return

        now = time.time()
        is_double_click = (
            now - self.last_click_time < 0.35
            and math.hypot(x - self.last_click_pos[0], y - self.last_click_pos[1]) < 10
        )
        self.last_click_time = now
        self.last_click_pos = (x, y)

        self.resize_handle = self._pick_handle(wx, wy)
        if self.resize_handle:
            self.resize_anchor = self._selected_edges(self._get_selected_obj())
            self.dragging = True
            return
        found = self._pick_object(wx, wy)
        if not found:
            self._deselect()
            self.panning = True
            return
        self._select(*found)
        if is_double_click:
            self._open_properties_popup()
        else:
            self._start_drag(x, y)
            obj = self._get_selected_obj()
            if self._on_arrival(obj, wx, wy):
                self.dragging_arrival = True
                self.drag_offset = (obj["endx"] - wx, obj["endy"] - wy)

    def _start_drag(self, x, y):
        obj = self._get_selected_obj()
        wx, wy = self.screen_to_world(x, y)
        self.dragging = True
        self.press_pos = (x, y)
        self.drag_offset = (obj["x"] - wx, obj["y"] - wy)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self.mouse = (x, y)
        if self.popup_visible:
            return
        if self.panning:
            self.offset_x -= dx / self.zoom
            self.offset_y -= dy / self.zoom
            return
        obj = self._get_selected_obj()
        if not self.dragging or obj is None:
            return
        wx, wy = self.screen_to_world(x, y)
        snap = self.snap_enabled and not modifiers & arcade.key.MOD_ALT
        if self.resize_handle:
            self._resize(obj, wx, wy, snap, modifiers & arcade.key.MOD_SHIFT)
            return
        if self.press_pos:
            if math.hypot(x - self.press_pos[0], y - self.press_pos[1]) < DRAG_THRESHOLD:
                return
            self.press_pos = None
        new_x, new_y = wx + self.drag_offset[0], wy + self.drag_offset[1]
        if snap:
            new_x, new_y = self._snap_position(self.selected_type, obj, new_x, new_y)
        if self.dragging_arrival:
            obj["endx"], obj["endy"] = new_x, new_y
        else:
            self._move_object(obj, new_x, new_y)

    def _resize(self, obj, wx, wy, snap, shift=False):
        """Muove i lati indicati dalla maniglia; quelli opposti restano fermi.

        Dagli angoli personaggi, anelli e simili conservano le proporzioni, gli oggetti no: Maiusc inverte.
        """
        if snap:
            wx, wy = self._snap_step(wx), self._snap_step(wy)
        left, bottom, right, top = self.resize_anchor
        if "l" in self.resize_handle:
            left = min(wx, right - 10)
        if "r" in self.resize_handle:
            right = max(wx, left + 10)
        if "b" in self.resize_handle:
            bottom = min(wy, top - 5)
        if "t" in self.resize_handle:
            top = max(wy, bottom + 5)
        if self.selected_type == "sprite" and len(self.resize_handle) == 2 and self._is_object(obj) == bool(shift):
            x0, y0, x1, y1 = self.resize_anchor
            factor = max((right - left) / (x1 - x0), (top - bottom) / (y1 - y0), 10 / min(x1 - x0, y1 - y0))
            width, height = round((x1 - x0) * factor), round((y1 - y0) * factor)
            left, right = (right - width, right) if "l" in self.resize_handle else (left, left + width)
            bottom, top = (top - height, top) if "b" in self.resize_handle else (bottom, bottom + height)
        self._move_object(obj, (left + right) / 2, self._anchor_y(obj, bottom, top))
        obj.update(width=right - left, height=top - bottom)

    def _anchor_y(self, obj, bottom, top):
        """La y di un elemento che occupa quelle quote: bordo superiore, piedi o centro secondo il tipo."""
        if self.selected_type == "platform":
            return top
        return bottom if obj["name"].upper() in config.FEET_ANCHORED_SPRITES else (bottom + top) / 2

    def on_mouse_release(self, x, y, button, modifiers):
        self.dragging = False
        self.dragging_arrival = False
        self.panning = False
        self.press_pos = None
        self.resize_handle = None
        self.resize_anchor = None
        if not self.popup_visible:
            self._commit()
            self._update_cursor()

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse = (x, y)
        self._update_cursor()

    def on_mouse_leave(self, x, y):
        self.mouse = (-1, -1)

    def _update_cursor(self):
        window = self.window
        name = window.CURSOR_DEFAULT
        if window.current_view is not self:
            return  # una sua finestra e' aperta sopra la mappa o una logica
        if self._modal:
            pass
        elif not self._in_canvas(*self.mouse):
            if self._ui_target(*self.mouse):
                name = window.CURSOR_HAND
        elif self.tool != "select":
            name = window.CURSOR_CROSSHAIR
        else:
            point = self.screen_to_world(*self.mouse)
            handle = self._pick_handle(*point)
            if handle:
                name = {
                    "tl": window.CURSOR_SIZE_UP_LEFT, "br": window.CURSOR_SIZE_DOWN_RIGHT,
                    "tr": window.CURSOR_SIZE_UP_RIGHT, "bl": window.CURSOR_SIZE_DOWN_LEFT,
                    "l": window.CURSOR_SIZE_LEFT, "r": window.CURSOR_SIZE_RIGHT,
                    "t": window.CURSOR_SIZE_UP, "b": window.CURSOR_SIZE_DOWN,
                }[handle]
            elif self._pick_object(*point):
                name = window.CURSOR_SIZE
        if name != self._cursor:
            self._cursor = name
            window.set_mouse_cursor(window.get_system_mouse_cursor(name))

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.picker and scroll_y:
            self.picker["scroll"] -= 1 if scroll_y > 0 else -1
        if self._modal or scroll_y == 0:
            return
        if self._in_canvas(x, y):
            self._zoom_at(x, y, 1.15 if scroll_y > 0 else 1 / 1.15)
        elif x >= self._canvas()[2]:
            self.panel_scroll_y -= scroll_y * 40

    # ------------------------------------------------------------------
    # Tastiera
    # ------------------------------------------------------------------

    def on_key_press(self, key, modifiers):
        if self.picker:
            if key == arcade.key.ESCAPE:
                self._close_picker()
            return
        if self.popup_visible:
            self._popup_key(key, modifiers)
            return
        if self.help_visible:
            self.help_visible = False
            return
        if modifiers & arcade.key.MOD_CTRL:
            action = {
                arcade.key.S: self.save_level,
                arcade.key.O: self.choose_project,
                arcade.key.M: self.show_map,
                arcade.key.L: self.show_logics,
                arcade.key.Z: self.redo if modifiers & arcade.key.MOD_SHIFT else self.undo,
                arcade.key.Y: self.redo,
                arcade.key.D: self.duplicate_selected,
                arcade.key.C: self.copy_selected,
                arcade.key.V: self.paste,
            }.get(key)
            if action:
                action()
            return
        if key in ARROWS:
            self._held_arrow = (key, bool(modifiers & arcade.key.MOD_SHIFT))
            self._held_time = 0.0
            self._move_arrow(*self._held_arrow)
            return
        if key in TOOL_KEYS:
            self._set_tool(TOOL_KEYS[key])
        elif key in (arcade.key.X, arcade.key.Y):
            self._toggle_flip("flipx" if key == arcade.key.X else "flipy")
        elif key == arcade.key.ESCAPE:
            if self.tool != "select":
                self._set_tool("select")
            elif self.selected_type:
                self._deselect()
            else:
                self.request_exit()
        elif key == arcade.key.PAGEUP:
            self._change_level(-1)
        elif key == arcade.key.PAGEDOWN:
            self._change_level(1)
        elif key in (arcade.key.EQUAL, arcade.key.PLUS, arcade.key.NUM_ADD, arcade.key.MINUS, arcade.key.NUM_SUBTRACT):
            left, bottom, right, top = self._canvas()
            factor = 1 / 1.2 if key in (arcade.key.MINUS, arcade.key.NUM_SUBTRACT) else 1.2
            self._zoom_at((left + right) / 2, (bottom + top) / 2, factor)
        else:
            action = {
                arcade.key.E: "edit_object", arcade.key.DELETE: "delete", arcade.key.F5: "playtest",
                arcade.key.F1: "help", arcade.key.F: "fit", arcade.key.H: "grid", arcade.key.B: "background", arcade.key.N: "snap",
                arcade.key.L: "edit_level", arcade.key.F11: "fullscreen",
            }.get(key)
            if action:
                self._run_action(action, None)
            else:
                self._edit_key(key, modifiers)
        if self.window:
            self._update_cursor()
        self._commit()

    def _edit_key(self, key, modifiers):
        """Tasti che agiscono sull'oggetto selezionato."""
        obj = self._get_selected_obj()
        if obj is None:
            return
        delta = 1 if modifiers & arcade.key.MOD_SHIFT else 10
        if key == arcade.key.K:
            if config.has_layer(obj):
                position = config.LAYERS.index(config.layer_of(obj))
                self._set_layer(obj, config.LAYERS[(position + 1) % len(config.LAYERS)])
        elif self.selected_type == "platform":
            if key == arcade.key.A:
                obj["width"] = max(10, obj["width"] - delta)
            elif key == arcade.key.D:
                obj["width"] = max(10, obj["width"] + delta)
            elif key == arcade.key.W:
                obj["height"] = max(5, obj["height"] - delta)
            elif key == arcade.key.S:
                obj["height"] = max(5, obj["height"] + delta)
            elif key == arcade.key.C:
                self._cycle_platform_color(obj)
        elif key in (arcade.key.A, arcade.key.D, arcade.key.W, arcade.key.S):
            _, cy, width, height = self._get_sprite_rect(obj)
            base = cy - height / 2
            if key in (arcade.key.A, arcade.key.D):
                width = max(10, width + (delta if key == arcade.key.D else -delta))
            else:
                height = max(5, height + (delta if key == arcade.key.S else -delta))
            # La base resta ferma, cosi' non si stacca dalla piattaforma
            obj.update(width=width, height=height, y=self._anchor_y(obj, base, base + height))
        elif key == arcade.key.G:
            self._cycle_goto(obj)
        elif key == arcade.key.P and self._is_ground_npc(obj):
            behavior = "patrol" if self._is_guard(obj) else "guard"
            self._set_behavior(obj, behavior)
            self._notify(f"Comportamento: {behavior.capitalize()}")

    def _move_arrow(self, key, fine):
        """Sposta l'oggetto selezionato oppure, senza selezione, la vista."""
        dx, dy = ARROWS[key]
        obj = self._get_selected_obj()
        if obj is None:
            self.offset_x += dx * 50 / self.zoom
            self.offset_y += dy * 50 / self.zoom
        else:
            step = 1 if fine else 10
            self._move_object(obj, obj["x"] + dx * step, obj["y"] + dy * step)

    def _release_arrow(self):
        if self._held_arrow:
            self._held_arrow = None
            self._commit()

    def on_key_release(self, key, modifiers):
        if self._held_arrow and self._held_arrow[0] == key:
            self._release_arrow()

    def on_deactivate(self):
        # Il rilascio dei tasti non arriva se la finestra perde il fuoco
        self._release_arrow()

    def on_update(self, delta_time):
        # ui_manager.enable() registra gia' il proprio on_update
        if self.status_timer > 0:
            self.status_timer -= delta_time
        if self._held_arrow:
            # Ripetizione tenendo premuta la freccia
            self._held_time += delta_time
            while self._held_time > 0.35:
                self._held_time -= 0.04
                self._move_arrow(*self._held_arrow)
        self._focus_waiting_field()

    def _focus_waiting_field(self):
        # Rimandato: il carattere del tasto che apre il popup non deve finire nel campo
        if self._focus_pending:
            field, self._focus_pending = self._focus_pending, None
            self._focus_field(field)

    # ------------------------------------------------------------------
    # Finestre aperte sopra la mappa o le logiche, che inoltrano qui i loro eventi
    # ------------------------------------------------------------------

    @property
    def dialog_open(self):
        return self.popup_visible or self.picker is not None

    def draw_dialog(self):
        w, h = self._size()
        if self.popup_visible:
            self._draw_popup(w, h)
        if self.picker:
            self._draw_picker(w, h)

    def update_dialog(self, delta_time):
        self.status_timer = max(0, self.status_timer - delta_time)
        self._focus_waiting_field()

    def dialog_press(self, x, y, button):
        self.mouse = (x, y)
        if self.picker:
            self._picker_click(x, y, button)

    def dialog_scroll(self, scroll_y):
        if self.picker and scroll_y:
            self.picker["scroll"] -= 1 if scroll_y > 0 else -1

    def dialog_key(self, key, modifiers):
        if not self.picker:
            self._popup_key(key, modifiers)
        elif key == arcade.key.ESCAPE:
            self._close_picker()

    def open_dialog(self, title, fields, on_values, note="", focus=None, width=560):
        """Finestra con dei campi; `on_values` riceve i valori scritti e solleva ValueError se non vanno bene."""
        def apply(event=None):
            try:
                on_values({key: field.text.strip() for key, field in self.popup_inputs.items()})
            except ValueError as e:
                text = str(e)
                self.popup_error = text[:1].upper() + text[1:]
                return
            self._commit()
            self._close_properties_popup()

        self._open_form(title, fields, apply, focus, width, note)
        self.popup_mode = "form"

    def confirm(self, title, lines, label, on_yes, style=ui.BUTTON_PRIMARY):
        """Chiede conferma prima di `on_yes`."""
        def accept(event=None):
            self._close_properties_popup()
            on_yes()
            self._commit()

        self._open_message(title, lines, [
            ("Annulla", self._close_properties_popup, ui.BUTTON_SECONDARY, 100),
            (label, accept, style, 130),
        ], accept)

    # ------------------------------------------------------------------
    # Popup
    # ------------------------------------------------------------------

    def _get_sprite_default_dimensions(self, sp):
        """Restituisce (width, height) di uno sprite che non ne ha di proprie."""
        key = sp["name"].lower()
        if key == "oggetto":
            texture = self._sprite_texture(sp)
            if texture:
                return float(texture.width), float(texture.height)
        if key in config.SPRITE_DEFAULT_SIZES:
            return config.get_sprite_size(key)
        return 100.0, 100.0

    def _open_form(self, title, fields, on_apply, focus=None, width=440, note=""):
        """Apre un popup con i campi (chiave, etichetta, valore, tipo).

        Il tipo e' "text", "texture", "image", "parallax", "reset" (pulsante
        che ripristina le dimensioni della texture), la tupla delle coppie (valore,
        etichetta) ammesse oppure una funzione che fa scegliere il valore da un elenco
        e lo assegna al campo che riceve. `note` e' una spiegazione sotto i campi.
        """
        self._close_properties_popup()
        self.popup_visible = True
        self._popup_submit = on_apply
        w, h = self._size()
        row_h = 38
        height = 58 + len(fields) * row_h + 78 + (18 if note else 0)
        left, bottom = int((w - width) / 2), int((h - height) / 2)
        self.popup_rect = (left, bottom, width, height)
        self.popup_title = title
        self.popup_names = {key: label for key, label, *_ in fields}
        if note:
            self.popup_labels.append((note, left + 24, bottom + 82))

        y = bottom + height - 58
        for key, label, value, kind in fields:
            self.popup_labels.append((label, left + 24, y - 14))
            x, field_w = left + 150, width - 174
            if isinstance(kind, tuple):
                field = _Choice(kind, value)
                for i, (_, button) in enumerate(field.buttons):
                    button.rect = arcade.LBWH(x + i * 88, y - 28, 82, 28)
                    self.ui_manager.add(button)
            elif kind in BACKGROUND_KEYS:
                field = _ImageField(kind, value, self._pick_field_image)
                field.button.rect = arcade.LBWH(x, y - 28, field_w, 28)
                self.ui_manager.add(field.button)
            elif callable(kind):
                field = _PickField(value, kind)
                field.button.rect = arcade.LBWH(x, y - 28, field_w, 28)
                self.ui_manager.add(field.button)
            elif kind == "reset":
                button = arcade.gui.UIFlatButton(text="Reimposta dimensioni originali", style=ui.BUTTON_SECONDARY)
                button.rect = arcade.LBWH(x, y - 28, field_w, 28)
                button.on_click = lambda event: self._fill_texture_size()
                self.ui_manager.add(button)
                y -= row_h
                continue
            else:
                field = arcade.gui.UIInputText(
                    x=x, y=y - row_h + 10, width=field_w, height=row_h - 10, text=str(value),
                    font_name=ui.FONT, font_size=11, text_color=ui.TEXT, caret_color=ui.TEXT,
                    border_color=ui.BORDER, border_width=1,
                )
                field.with_background(color=ui.CANVAS).with_padding(left=7, right=7, top=4)
                self.ui_manager.add(field)
            self.popup_inputs[key] = field
            y -= row_h

        # Valori mostrati all'apertura: "Applica" scrive solo i campi modificati
        self.popup_initial = {key: field.text for key, field in self.popup_inputs.items()}
        self._add_popup_buttons([
            ("Annulla", self._close_properties_popup, ui.BUTTON_SECONDARY, 100),
            ("Applica", on_apply, ui.BUTTON_PRIMARY, 100),
        ])
        text_fields = [key for key, field in self.popup_inputs.items() if isinstance(field, arcade.gui.UIInputText)]
        self._focus_pending = focus if focus in text_fields else next(iter(text_fields), None)
        self.ui_manager.enable()

    def _add_popup_buttons(self, buttons):
        """Pulsanti (testo, funzione, stile, larghezza) allineati a destra."""
        left, bottom, width, _ = self.popup_rect
        x = left + width - 24 - sum(b[3] for b in buttons) - 8 * (len(buttons) - 1)
        for text, on_click, style, button_w in buttons:
            button = arcade.gui.UIFlatButton(text=text, x=x, y=bottom + 18, width=button_w, height=32, style=style)
            button.on_click = on_click
            self.ui_manager.add(button)
            x += button_w + 8

    def _draw_popup(self, w, h):
        arcade.draw_lrbt_rectangle_filled(0, w, 0, h, (10, 11, 14, 170))
        left, bottom, width, height = self.popup_rect
        ui.draw_box(left, bottom, width, height, ui.SURFACE, ui.BORDER, radius=10)
        ui.draw_label(self.popup_title, left + 24, bottom + height - 28, size=14, bold=True)
        for text, x, y in self.popup_labels:
            ui.draw_label(text, x, y, ui.MUTED, 10)
        if self.popup_error:
            ui.draw_label(self.popup_error, left + 24, bottom + 62, (255, 128, 128, 255), 10)
        self.ui_manager.draw()

    def _focus_field(self, key):
        """Attiva un campo di testo selezionandone il contenuto."""
        for name, field in self.popup_inputs.items():
            if isinstance(field, arcade.gui.UIInputText) and name != key and field.active:
                field.deactivate()
        field = self.popup_inputs.get(key)
        if field is not None:
            field.activate()
            field.caret.select_paragraph(0, 0)
            field.trigger_full_render()

    def _active_field(self):
        return next(
            (key for key, field in self.popup_inputs.items()
             if isinstance(field, arcade.gui.UIInputText) and field.active),
            None,
        )

    def _popup_key(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            self._close_properties_popup()
        elif key == arcade.key.TAB and self.popup_inputs:
            names = [k for k, f in self.popup_inputs.items() if isinstance(f, arcade.gui.UIInputText)]
            active = self._active_field()
            step = -1 if modifiers & arcade.key.MOD_SHIFT else 1
            if names:
                self._focus_field(names[(names.index(active) + step) % len(names)] if active else names[0])
        elif key in (arcade.key.ENTER, arcade.key.NUM_ENTER):
            self._popup_submit()

    def _open_properties_popup(self, focus=None):
        obj = self._get_selected_obj()
        if obj is None:
            return
        if self.selected_type == "platform":
            title = "Piattaforma"
            fields = [
                ("x", "X (centro)", f"{obj['x']:.0f}", "text"),
                ("y", "Y (bordo superiore)", f"{obj['y']:.0f}", "text"),
                ("width", "Larghezza", f"{obj['width']:.0f}", "text"),
                ("height", "Altezza", f"{obj['height']:.0f}", "text"),
                ("color", "Colore", self._color_to_name(obj["color"]), "text"),
                ("texture", "Texture", obj.get("texture", ""), "texture"),
                *self._texture_size_fields(obj, obj.get("texture")),
            ]
            if config.is_lift(obj):
                title = "Ascensore"
                fields[:2] = [
                    ("x", "Partenza X (centro)", f"{obj['x']:.0f}", "text"),
                    ("y", "Partenza Y (sopra)", f"{obj['y']:.0f}", "text"),
                    ("endx", "Arrivo X (centro)", f"{obj['endx']:.0f}", "text"),
                    ("endy", "Arrivo Y (sopra)", f"{obj['endy']:.0f}", "text"),
                    ("speed", "Velocità", f"{obj['speed']:g}", "text"),
                ]
            yes_no = (("no", "No"), ("si", "Sì"))
            fields += [
                ("platform", "Platform (solida)", "si" if config.is_solid(obj) else "no", yes_no),
                ("destructible", "Destructible", "si" if obj.get("destructible") else "no", yes_no),
                ("hits", "Colpi per romperla", str(obj.get("hits", 1)), "text"),
            ]
            if config.is_lift(obj):
                fields.append(("auto", "Spola automatica", "si" if obj.get("auto", True) else "no", yes_no))
        else:
            name = obj["name"].upper()
            title = TOOL_LABELS.get(name.lower(), name)
            _, _, width, height = self._get_sprite_rect(obj)
            feet = name in config.FEET_ANCHORED_SPRITES
            base = "Y (base)" if name == "TRAPFIRE" else "Y (piedi)"
            fields = [
                ("name", "Tipo", obj["name"], "text"),
                ("x", "X (centro)", f"{obj['x']:.0f}", "text"),
                ("y", base if feet else "Y (centro)", f"{obj['y']:.0f}", "text"),
                ("width", "Larghezza", f"{width:.0f}", "text"),
                ("height", "Altezza", f"{height:.0f}", "text"),
            ]
            for key, label in (("flipx", "Flip orizzontale"), ("flipy", "Flip verticale")):
                fields.append((key, label, "si" if obj.get(key) else "no", (("no", "No"), ("si", "Sì"))))
            if self._is_ground_npc(obj):
                fields += [
                    ("behavior", "Comportamento", "guard" if self._is_guard(obj) else "patrol",
                     tuple((behavior, behavior.capitalize()) for behavior in config.BEHAVIORS)),
                    ("guardinterval", "Guard: flip ogni (s)", f"{config.guard_interval(obj):g}", "text"),
                ]
            if name == "OGGETTO":
                # Immagine, flip e logica sono nel pannello; il tipo resta questo
                fields = fields[1:5]
        fields += self._logic_fields(obj)
        self.popup_mode = "object"
        self._open_form(title, fields, self._apply_properties, focus or "x")

    def _logic_fields(self, obj):
        """Campi del popup per i parametri della logica di un elemento."""
        logic = config.object_logic(obj)
        if logic is None:
            return []
        kinds = {"level": self._pick_field_level, "image": self._pick_field_param_image}
        fields = [(f"p.{param['name']}", self._param_label(param)[:20], obj.get("params", {}).get(param["name"], ""),
                   kinds.get(param["type"], "text")) for param in logic["params"]]
        if self._logic_action_label(logic):
            fields.append(("actionlabel", "Testo dell'azione", obj.get("actionlabel", ""), "text"))
        return fields

    def _close_properties_popup(self, event=None):
        self.popup_visible = False
        self.popup_inputs = {}
        self.popup_initial = {}
        self.popup_labels = []
        self.popup_error = ""
        self._focus_pending = None
        self.ui_manager.clear()
        self.ui_manager.disable()

    def _changed_fields(self):
        """Solo i campi modificati: gli altri conservano decimali e valori predefiniti."""
        return {
            key: field.text.strip()
            for key, field in self.popup_inputs.items()
            if field.text != self.popup_initial.get(key)
        }

    def _apply_properties(self, event=None):
        obj = self._get_selected_obj()
        if obj is None:
            self._close_properties_popup()
            return
        try:
            updates, removed = self._parse_property_changes(obj, self._changed_fields())
        except ValueError as e:
            # Il popup resta aperto, con i valori scritti
            self._show_invalid(str(e))
            return
        obj.update(updates)
        for key in removed:
            obj.pop(key, None)
        self._commit()
        self._close_properties_popup()

    def _parse_property_changes(self, obj, changed):
        """Valida i campi modificati e restituisce (valori da scrivere, chiavi da rimuovere).

        Solleva ValueError prima di qualsiasi modifica all'oggetto.
        """
        updates = {}
        removed = []
        for key, text in changed.items():
            if key.startswith("p."):
                name = key[2:]
                try:
                    logiche.check_param_value(logiche.find_param(config.object_logic(obj), name)["type"], text)
                except ValueError:
                    raise ValueError(key) from None
                params = {**updates.get("params", obj.get("params", {})), name: text}
                updates["params"] = {name: value for name, value in params.items() if value}
            elif key == "actionlabel":
                config.check_action_label(text)
                if text:
                    updates[key] = text
                else:
                    removed.append(key)
            elif key == "texture" and not text:
                removed.append(key)
            elif key in config.FLIP_KEYS:
                if text == "si":
                    updates[key] = True
                else:
                    removed.append(key)
            elif key in ("platform", "destructible", "auto"):
                # Si scrive solo il valore diverso da quello predefinito
                if (text == "si") == (key != "destructible"):
                    removed.append(key)
                else:
                    updates[key] = text == "si"
            elif key == "hits":
                if not text.isdecimal() or int(text) < 1:
                    raise ValueError(key)
                if int(text) == 1:
                    removed.append(key)
                else:
                    updates[key] = int(text)
            elif key in ("texturewidth", "textureheight"):
                value = self._parse_texture_size(key, text, self.popup_inputs["texture"].text)
                if value is None:
                    removed.append(key)
                else:
                    updates[key] = value
            elif key in ("x", "y", "endx", "endy", "speed", "width", "height", "guardinterval"):
                try:
                    value = float(text)
                except ValueError:
                    raise ValueError(key) from None
                if not math.isfinite(value) or (key not in ("x", "y", "endx", "endy") and value <= 0):
                    raise ValueError(key)
                if key == "speed" and value > LIFT_MAX_SPEED:
                    raise ValueError(key)
                if self.selected_type == "platform" and key in ("width", "height"):
                    value = max(10 if key == "width" else 5, value)
                updates[key] = value
            elif key == "behavior":
                if text == config.BEHAVIORS[0]:
                    removed.append(key)
                else:
                    updates[key] = text
            elif key == "color":
                color_name = text.upper()
                color = dict(self.platform_colors).get(color_name) or getattr(arcade.color, color_name, None)
                if not isinstance(color, tuple):
                    raise ValueError(key)
                updates["color"] = color
            elif key == "name":
                name = text.upper()
                if name.lower() not in config.SPRITE_DEFAULT_SIZES:
                    raise ValueError(key)
                if name == "CAPITANO" and any(
                    sp is not obj and sp["name"].upper() == "CAPITANO"
                    for sp in self.level.get("sprites", [])
                ):
                    raise ValueError("Capitano già presente")
                updates["name"] = name
            else:
                updates[key] = text
        if updates.get("params") == {}:
            del updates["params"]
            removed.append("params")
        if not self._is_ground_npc({**obj, **updates}):
            # Cambiato in un tipo senza comportamento
            for key in ("behavior", "guardinterval"):
                updates.pop(key, None)
                removed.append(key)
        if not config.element_kind({**obj, **updates}):
            for key in ("logic", "params", "actionlabel"):
                updates.pop(key, None)
                removed.append(key)
        return updates, removed

    def _open_level_properties_popup(self, focus=None):
        """Apre il popup con dimensioni e sfondo del livello corrente."""
        level = self.level
        self.popup_mode = "level"
        self._open_form("Proprietà del livello", [
            ("name", "Nome", level["name"], "text"),
            ("width", "Larghezza", int(level.get("width", 1920)), "text"),
            ("height", "Altezza", int(level.get("height", 1080)), "text"),
            ("backgroundtype", "Tipo di sfondo", level.get("backgroundtype", "parallax"),
             tuple((kind, label) for kind, label, _ in BACKGROUNDS)),
            ("parallaximages", "File parallasse", "\n".join(level.get("parallaximages", [])), "parallax"),
            ("backgroundtexture", "File texture", level.get("backgroundtexture", ""), "texture"),
            *self._texture_size_fields(level, level.get("backgroundtexture")),
            ("backgroundimage", "File immagine", level.get("backgroundimage", ""), "image"),
        ], self._apply_level_properties, focus, width=560)

    def _apply_level_properties(self, event=None):
        updates, removed = {}, []
        for key, text in self._changed_fields().items():
            if key == "name":
                try:
                    config.check_level_name(text)
                    if set(text) & set("{}"):
                        raise ValueError("Il nome non può contenere parentesi graffe")  # nelle logiche sono parametri
                    if config.level_index(text) not in (None, self.current_level_idx):
                        raise ValueError("C'è già un livello con questo nome")
                except ValueError as e:
                    self.popup_error = str(e)
                    return
                updates[key] = text
            elif key in ("width", "height"):
                if not text.isdigit() or int(text) < 100:
                    label = "larghezza" if key == "width" else "altezza"
                    self.popup_error = f"Valore non valido: {label} (numero intero, almeno 100)"
                    return
                updates[key] = int(text)
            elif key in ("texturewidth", "textureheight"):
                try:
                    value = self._parse_texture_size(key, text, self.popup_inputs["backgroundtexture"].text)
                except ValueError as e:
                    self._show_invalid(str(e))
                    return
                if value is None:
                    removed.append(key)
                else:
                    updates[key] = value
            elif key == "parallaximages" and text:
                updates[key] = text.splitlines()
            elif text:
                updates[key] = text
            else:
                removed.append(key)
        if "name" in updates:
            config.replace_goto(LEVELS, LOGICS, self.level["name"], updates["name"])
        self.level.update(updates)
        for key in removed:
            self.level.pop(key, None)
        self._commit()
        self._close_properties_popup()

    # ------------------------------------------------------------------
    # Scelta di texture e sfondi
    # ------------------------------------------------------------------

    @staticmethod
    def _clear_texture_size(owner):
        """Toglie le dimensioni personalizzate: valgono quelle dell'immagine."""
        owner.pop("texturewidth", None)
        owner.pop("textureheight", None)

    def _set_texture(self, owner, key, path):
        """Imposta la texture; se cambia immagine si riparte dalle sue dimensioni."""
        if not self._same_file(path, owner.get(key)):
            self._clear_texture_size(owner)
        if path:
            owner[key] = path
        else:
            owner.pop(key, None)

    @staticmethod
    def _same_file(first, second):
        first, second = config.find_image(first), config.find_image(second)
        return bool(first and second) and os.path.samefile(first, second)

    def _texture_size_fields(self, owner, path):
        """Campi del popup per le dimensioni della texture."""
        texture = self._file_texture(path) if path else None
        width, height = config.texture_size(owner, texture) if texture else ("", "")
        return [
            ("texturewidth", "Larghezza texture", f"{width:g}" if texture else "", "text"),
            ("textureheight", "Altezza texture", f"{height:g}" if texture else "", "text"),
            ("reset", "", "", "reset"),
        ]

    def _fill_texture_size(self):
        """Scrive nei campi del popup le dimensioni originali della texture scelta."""
        path = self.popup_inputs["texture" if self.popup_mode == "object" else "backgroundtexture"].text
        texture = self._file_texture(path) if path else None
        self.popup_inputs["texturewidth"].text = str(texture.width) if texture else ""
        self.popup_inputs["textureheight"].text = str(texture.height) if texture else ""

    def _parse_texture_size(self, key, text, path):
        """Dimensione da scrivere, o None se e' quella dell'immagine. Solleva ValueError(key)."""
        if not text or not path:
            return None
        try:
            value = float(text)
        except ValueError:
            raise ValueError(key) from None
        if not math.isfinite(value) or value < TEXTURE_MIN:
            raise ValueError(key)
        texture = self._file_texture(path)
        native = texture and (texture.width if key == "texturewidth" else texture.height)
        return None if value == native else value

    def _show_invalid(self, key):
        limit = {
            "texturewidth": f" (almeno {TEXTURE_MIN})", "textureheight": f" (almeno {TEXTURE_MIN})",
            "speed": f" (maggiore di 0, fino a {LIFT_MAX_SPEED})",
        }.get(key, "")
        self.popup_error = f"Valore non valido: {self.popup_names.get(key, key)}{limit}"

    def _pick_object_texture(self):
        """Sceglie la texture della piattaforma selezionata."""
        obj = self._get_selected_obj()

        def apply(path):
            self._set_texture(obj, "texture", path)
            self._commit()

        self._open_picker("texture", obj.get("texture", ""), apply)

    def _pick_object_image(self):
        """Sceglie l'immagine dell'oggetto selezionato, che ne prende le dimensioni."""
        obj = self._get_selected_obj()

        def apply(path):
            if path == obj.get("image", ""):
                return
            for key in ("image", "width", "height", *(() if path else config.FLIP_KEYS)):
                obj.pop(key, None)
            if path:
                obj["image"] = path
            if not self._is_animated(path):
                obj.pop("animation", None)
            self._commit()

        self._open_picker("object", obj.get("image", ""), apply)

    def _pick_field_level(self, field):
        """Sceglie il livello per un campo del popup aperto."""
        self.ui_manager.disable()
        self._pick_level(field.text, field.set)

    def _pick_level(self, current, apply):
        entries = [(level["name"], None, level["name"] == current, 0) for level in LEVELS]
        self._show_picker("Scegli il livello di destinazione", "I livelli si creano dal pannello o dalla mappa",
                          entries, apply, levels=True)

    def _pick_field_param_image(self, field):
        """Sceglie l'immagine per un parametro nel popup aperto."""
        self.ui_manager.disable()
        self._open_picker("object", field.text, field.set)

    # --- Logica dell'elemento selezionato ---

    def _pick_object_param(self, name):
        """Sceglie il livello, l'immagine o il segnale indicato da un parametro dell'elemento."""
        obj = self._get_selected_obj()
        kind = logiche.find_param(config.object_logic(obj), name)["type"]
        current = obj.get("params", {}).get(name, "")

        def apply(value):
            config.set_param(obj, name, value)
            self._commit()

        if kind == "level":
            self._pick_level(current, apply)
        elif kind == "image":
            self._open_picker("object", current, apply)
        else:
            self.pick_signal(current, apply, lambda: self._open_properties_popup(f"p.{name}"))

    def pick_signal(self, current, apply, on_new, rows=()):
        """Sceglie un segnale gia' usato nel progetto; `on_new` fa scrivere un nome nuovo."""
        new = object()
        names = config.used_signals()
        if not names and not rows:
            on_new()
            return
        rows = [*rows, *((name, name, "", name == current, None) for name in names),
                (new, "Nome nuovo...", "Lettere minuscole, numeri e _", False, ui.ACCENT)]
        self.show_rows("Scegli il segnale", "Chi invia e chi riceve devono usare lo stesso nome", rows,
                       lambda value: on_new() if value is new else apply(value))

    def _pick_object_logic(self):
        """Sceglie la logica dell'elemento tra quelle del progetto, o ne crea una."""
        obj = self._get_selected_obj()
        current = (obj.get("logic") or "").casefold()
        new = object()

        def apply(name):
            if name is new:
                self.new_logic(lambda logic: (self._assign_logic(obj, logic), self._commit(), self.show_logics(logic)))
                return
            self._assign_logic(obj, logiche.find(name, LOGICS))
            self._commit()

        kind = config.element_kind(obj)
        rows = [("", "Nessuna", "L'oggetto è solo un'immagine" if kind == "object" else "Nessun comportamento in più",
                 not current, None)]
        for logic in sorted(LOGICS, key=lambda logic: logic["name"].casefold()):
            ignored = logiche.unsupported(logic, kind)
            note = f"Qui senza effetto: {', '.join(ignored)}" if ignored else logic["description"]
            rows.append((logic["name"], logic["name"], note, logic["name"].casefold() == current,
                         ui.WARNING if ignored else None))
        rows.append((new, "Nuova logica...", "Vuota o da un modello, poi si apre il grafo", False, ui.ACCENT))
        self.show_rows("Scegli la logica", "Cambiando una logica cambiano tutti gli elementi che la usano", rows, apply)

    def _assign_logic(self, obj, logic):
        """Assegna la logica, o la toglie con None. I parametri con lo stesso nome conservano il valore."""
        def starts_sprite(logic):
            return logic is not None and any(node["type"] == "sprite" for node in logic["nodes"])

        started = starts_sprite(config.object_logic(obj))
        obj.pop("logic", None)
        params = obj.pop("params", {})
        if logic is None:
            return
        obj["logic"] = logic["name"]
        for param in logic["params"]:
            config.set_param(obj, param["name"], params.get(param["name"]))
        ignored = logiche.unsupported(logic, config.element_kind(obj))
        if ignored:
            self._notify(f"Su {logiche.ELEMENTS[config.element_kind(obj)]} non hanno effetto: {', '.join(ignored)}",
                         error=True, seconds=6)
        if starts_sprite(logic) and not started and self._is_animated(obj.get("image")):
            obj["animation"] = "event"  # l'animazione la avvia la logica

    def _copy_object_logic(self):
        """Da' all'elemento una copia della sua logica, da cambiare senza toccare gli altri."""
        obj = self._get_selected_obj()
        logic = copy.deepcopy(config.object_logic(obj))
        logic["name"] = logiche.free_name(logic["name"], LOGICS)
        obj["logic"] = config.add_logic(logic)["name"]
        self._notify(f"Ora usa: {logic['name']}", seconds=4)

    def new_logic(self, on_created):
        """Crea una logica vuota o da un modello, scelto in un elenco, e la passa a `on_created`."""
        rows = [("", "Vuota", "Si parte da un grafo senza nodi", False, None)]
        rows += [(name, name, model["description"], False, None) for name, model in logiche.TEMPLATES.items()]
        self.show_rows("Nuova logica", "Un modello viene copiato nel progetto e si può modificare", rows, lambda name: (
            on_created(config.add_logic(logiche.from_template(name or None, LOGICS)))))

    def _pick_field_image(self, field):
        """Sceglie l'immagine per un campo del popup aperto."""
        def apply(path):
            changed = field.kind == "texture" and not self._same_file(path, field.text)
            field.set(path)
            if changed:
                self._fill_texture_size()
            if path and self.popup_mode == "level":
                self.popup_inputs["backgroundtype"].choose(field.kind)

        # I pulsanti del popup sotto la finestra non devono ricevere i clic
        self.ui_manager.disable()
        self._open_picker(field.kind, field.text, apply)

    def _background_files(self, kind):
        """File dello sfondo del livello per il tipo indicato."""
        value = self.level.get(BACKGROUND_KEYS[kind]) or []
        return [value] if isinstance(value, str) else value

    def _choose_background(self, kind):
        """Cambia tipo di sfondo; se manca il file, o il tipo e' gia' attivo, lo fa scegliere."""
        if self._background_files(kind) and kind != self.level.get("backgroundtype", "parallax"):
            self.level["backgroundtype"] = kind
            self._commit()
        else:
            self._pick_background(kind)

    def _pick_background(self, kind):
        def apply(text):
            key = BACKGROUND_KEYS[kind]
            if kind == "texture":
                self._set_texture(self.level, key, text)
            elif text:
                self.level[key] = text.splitlines() if kind == "parallax" else text
            else:
                self.level.pop(key, None)
            self.level["backgroundtype"] = kind
            self._commit()

        self._open_picker(kind, "\n".join(self._background_files(kind)), apply)

    def _open_picker(self, kind, current, on_pick):
        """Apre la scelta di una texture, di un'immagine o di una serie di parallasse."""
        # Riletti ogni volta: i file aggiunti alle cartelle compaiono subito
        self._file_textures = {path: tex for path, tex in self._file_textures.items() if tex}
        self._object_textures = {path: tex for path, tex in self._object_textures.items() if tex}
        self._backgrounds = {}
        title, folder, groups = {
            "texture": ("Scegli una texture", "texture", [[p] for p in config.list_textures()]),
            "image": ("Scegli l'immagine di sfondo", "images", [[p] for p in config.list_images()]),
            "object": ("Scegli l'immagine dell'oggetto", "sprites", [[p] for p in config.list_object_images()]),
            "parallax": ("Scegli la prima immagine della parallasse", "images", config.list_parallax_series()),
        }[kind]
        current_files = [config.find_image(path) for path in current.splitlines()]
        entries = [("", None, not current, 0)]
        for group in groups:
            files = [os.path.normpath(config.find_image(path)) for path in group]
            stamped = tuple((file, os.path.getmtime(file)) for file in files)
            if kind == "parallax":
                thumb = ui.stack_thumbnail(stamped)
            else:
                # Di un'animazione basta il primo fotogramma
                thumb = kind == "object" and ui.first_frame(*stamped[0]) or ui.thumbnail(*stamped[0])
            selected = files == [os.path.normpath(file) if file else None for file in current_files]
            entries.append(("\n".join(group), thumb, selected, len(group)))
        self._show_picker(title, f"Per aggiungerne altre, copia le immagini nella cartella {folder}", entries, on_pick)

    def _show_picker(self, title, note, entries, on_pick, levels=False):
        """Mostra le voci (valore, anteprima, scelta corrente, numero di immagini).

        Con `levels` i valori sono nomi di livelli e le anteprime si preparano man mano.
        """
        self.picker = {
            "title": title, "note": note, "entries": entries, "on_pick": on_pick, "levels": levels,
            "rows": False, "scroll": 0, "rects": [], "card": (0, 0, 0, 0),
        }
        self.ui_manager.disable()  # i pulsanti di un popup sotto l'elenco non devono ricevere i clic
        self._update_cursor()

    def show_rows(self, title, note, rows, on_pick):
        """Mostra un elenco di voci (valore, nome, descrizione, scelta corrente, colore o None)."""
        self._show_picker(title, note, rows, on_pick)
        self.picker["rows"] = True

    def level_preview(self, level, build=True):
        """Anteprima di un livello, rifatta se e' cambiato. Con `build` False solo se e' gia' pronta."""
        from .map_view import draw_preview  # i due moduli si richiamano a vicenda

        saved, texture = self._level_previews.get(level["file"], (None, None))
        if saved == level:
            return texture
        if not build:
            return None

        def sprite_texture(sprite):
            frame = self._sprite_texture(sprite)
            if frame:
                frame = config.flip_frames([frame], sprite.get("flipx"), sprite.get("flipy"))[0]
            return frame, self._get_sprite_rect(sprite)

        texture = arcade.Texture(draw_preview(level, sprite_texture))
        self._level_previews[level["file"]] = copy.deepcopy(level), texture
        return texture

    def _close_picker(self):
        self.picker = None
        if self.popup_visible:
            self.ui_manager.enable()
        self._update_cursor()

    def _picker_click(self, x, y, button):
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        left, bottom, width, height = self.picker["card"]
        for x1, y1, x2, y2, path in self.picker["rects"]:
            if x1 <= x <= x2 and y1 <= y <= y2:
                on_pick = self.picker["on_pick"]
                self._close_picker()
                if path is not None:
                    on_pick(path)
                return
        if not (left <= x <= left + width and bottom <= y <= bottom + height):
            self._close_picker()

    def _draw_picker(self, w, h):
        """Griglia con le anteprime delle immagini disponibili, o elenco di voci."""
        picker = self.picker
        if picker["rows"]:
            self._draw_picker_rows(w, h)
            return
        columns, tile_w, tile_h, gap = 5, 118, 132, 10
        rows = math.ceil(len(picker["entries"]) / columns)
        shown = max(1, min(rows, 4, int((h - 40 - 122) // (tile_h + gap))))
        picker["scroll"] = max(0, min(picker["scroll"], rows - shown))
        width = 48 + columns * tile_w + (columns - 1) * gap
        height = 122 + shown * (tile_h + gap)
        left, bottom = int((w - width) / 2), int((h - height) / 2)
        picker["card"] = (left, bottom, width, height)
        picker["rects"] = rects = []

        arcade.draw_lrbt_rectangle_filled(0, w, 0, h, (10, 11, 14, 170))
        ui.draw_box(left, bottom, width, height, ui.SURFACE, ui.BORDER, radius=10)
        ui.draw_label(picker["title"], left + 24, bottom + height - 28, size=14, bold=True)

        mx, my = self.mouse
        first = picker["scroll"] * columns
        built = False  # al massimo un'anteprima di livello per fotogramma
        for i, (path, texture, selected, count) in enumerate(picker["entries"][first:first + shown * columns]):
            x = left + 24 + (i % columns) * (tile_w + gap)
            y = bottom + height - 56 - tile_h - (i // columns) * (tile_h + gap)
            hover = x <= mx <= x + tile_w and y <= my <= y + tile_h
            fill = ui.ACCENT_DARK if selected else ui.HOVER if hover else ui.RAISED
            ui.draw_box(x, y, tile_w, tile_h, fill, ui.ACCENT if selected or hover else ui.BORDER, radius=6)
            cx, cy = x + tile_w / 2, y + 78
            if picker["levels"]:
                level = LEVELS[config.level_index(path)]
                texture = self.level_preview(level, build=False)
                if texture is None and not built:
                    texture, built = self.level_preview(level), True
            if texture:
                scale = min(1, 106 / texture.width, 92 / texture.height)
                arcade.draw_texture_rect(texture, arcade.XYWH(cx, cy, texture.width * scale, texture.height * scale))
            else:
                ui.draw_box(cx - 30, cy - 30, 60, 60, ui.CANVAS, ui.BORDER, radius=6)
                arcade.draw_line(cx - 16, cy - 16, cx + 16, cy + 16, ui.DANGER if not path else ui.MUTED, 2)
            name = path if picker["levels"] else os.path.basename(path.split("\n")[0]) or "Nessuna"
            if len(name) > 17:
                name = name[:15] + "..."
            if count > 1:
                ui.draw_box(x + 6, y + tile_h - 24, 76, 18, (*ui.SURFACE[:3], 235), radius=4)
                ui.draw_label(f"{count} immagini", x + 44, y + tile_h - 15, size=8.5, anchor_x="center")
            ui.draw_label(name, cx, y + 13, ui.WHITE if selected else ui.TEXT, 9, anchor_x="center")
            rects.append((x, y, x + tile_w, y + tile_h, path))

        self._draw_picker_footer(rows, shown)

    def _draw_picker_rows(self, w, h):
        picker = self.picker
        width, row_h, gap = 560, 44, 6
        rows = len(picker["entries"])
        shown = max(1, min(rows, 11, int((h - 40 - 122) // (row_h + gap))))
        picker["scroll"] = max(0, min(picker["scroll"], rows - shown))
        height = 122 + shown * (row_h + gap)
        left, bottom = int((w - width) / 2), int((h - height) / 2)
        picker["card"] = (left, bottom, width, height)
        picker["rects"] = []
        arcade.draw_lrbt_rectangle_filled(0, w, 0, h, (10, 11, 14, 170))
        ui.draw_box(left, bottom, width, height, ui.SURFACE, ui.BORDER, radius=10)
        ui.draw_label(picker["title"], left + 24, bottom + height - 28, size=14, bold=True)
        x, row_w = left + 24, width - 48
        for i, (value, name, detail, selected, color) in enumerate(picker["entries"][picker["scroll"]:][:shown]):
            y = bottom + height - 56 - row_h - i * (row_h + gap)
            hover = x <= self.mouse[0] <= x + row_w and y <= self.mouse[1] <= y + row_h
            fill = ui.ACCENT_DARK if selected else ui.HOVER if hover else ui.RAISED
            ui.draw_box(x, y, row_w, row_h, fill, ui.ACCENT if selected or hover else ui.BORDER, radius=6)
            if color:
                ui.draw_box(x + 8, y + 8, 5, row_h - 16, color, radius=2)
            ui.draw_label(name, x + 22, y + (row_h * 0.68 if detail else row_h / 2), size=11, bold=True)
            if detail:
                ui.draw_label(detail if len(detail) <= 78 else detail[:76] + "...", x + 22, y + row_h * 0.29, ui.MUTED, 9)
            picker["rects"].append((x, y, x + row_w, y + row_h, value))
        self._draw_picker_footer(rows, shown)

    def _draw_picker_footer(self, rows, shown):
        picker = self.picker
        left, bottom, width, _ = picker["card"]
        rects, (mx, my) = picker["rects"], self.mouse
        note = picker["note"]
        if rows > shown:
            note = f"Righe {picker['scroll'] + 1}-{picker['scroll'] + shown} di {rows}: usa la rotellina per scorrere"
        ui.draw_label(note, left + 24, bottom + 34, ui.MUTED, 9)
        bx, by = left + width - 124, bottom + 18
        hover = bx <= mx <= bx + 100 and by <= my <= by + 32
        ui.draw_box(bx, by, 100, 32, ui.HOVER if hover else ui.RAISED, ui.BORDER)
        ui.draw_label("Annulla", bx + 50, by + 17, size=11, anchor_x="center")
        rects.append((bx, by, bx + 100, by + 32, None))

    def _open_exit_popup(self, leave):
        """Chiede se salvare prima di chiudere l'editor o cambiare progetto (`leave`)."""
        self._leave = leave
        leaving = leave == self.window.close
        self._open_message("Modifiche non salvate", [
            f"Vuoi salvare livelli e logiche prima di {'uscire' if leaving else 'cambiare progetto'}?",
        ], [
            ("Annulla", self._close_properties_popup, ui.BUTTON_SECONDARY, 90),
            ("Esci senza salvare" if leaving else "Non salvare", lambda event: leave(), ui.BUTTON_DANGER, 160),
            ("Salva ed esci" if leaving else "Salva", self._save_and_exit, ui.BUTTON_PRIMARY, 130),
        ], self._save_and_exit)
        self.popup_mode = "confirm"

    def _open_message(self, title, lines, buttons, on_enter):
        """Finestra con un testo e dei pulsanti; Invio esegue `on_enter`."""
        self._close_properties_popup()
        self.help_visible = False
        self.picker = None
        self.popup_mode = "form"
        self.popup_visible = True
        self._popup_submit = on_enter
        w, h = self._size()
        height = 138 + 22 * len(lines)
        left, bottom = int((w - 460) / 2), int((h - height) / 2)
        self.popup_rect = (left, bottom, 460, height)
        self.popup_title = title
        self.popup_labels = [(line, left + 24, bottom + height - 68 - 22 * i) for i, line in enumerate(lines)]
        self._add_popup_buttons(buttons)
        self.ui_manager.enable()

    def _save_and_exit(self, event=None):
        if self.save_level():
            self._leave()
        else:
            self._close_properties_popup()

    def _draw_help(self, w, h):
        arcade.draw_lrbt_rectangle_filled(0, w, 0, h, (10, 11, 14, 170))
        width, height = 780, 530
        left, bottom = int((w - width) / 2), int((h - height) / 2)
        ui.draw_box(left, bottom, width, height, ui.SURFACE, ui.BORDER, radius=10)
        ui.draw_label("Scorciatoie", left + 28, bottom + height - 30, size=15, bold=True)
        ui.draw_label("Un clic o un tasto per chiudere", left + width - 28, bottom + height - 30,
                      ui.MUTED, 9, anchor_x="right")
        for column, sections in enumerate((SHORTCUTS[:2], SHORTCUTS[2:])):
            x = left + 28 + column * 370
            y = bottom + height - 72
            for title, rows in sections:
                ui.draw_label(title.upper(), x, y, ui.ACCENT, 9, bold=True)
                y -= 24
                for keys, description in rows:
                    ui.draw_label(keys, x, y, ui.TEXT, 10, bold=True)
                    ui.draw_label(description, x + 160, y, ui.MUTED, 10)
                    y -= 22
                y -= 12
