"""Editor di livelli WYSIWYG per Capitano."""

import arcade
import arcade.gui
import math
import os

from . import config
from .config import (
    LEVELS,
    WINDOW_WIDTH, WINDOW_HEIGHT,
    SPRITE_FOLDER,
    _resolve_sprite_path,
    load_sprite_sheet,
    SETTINGS_MD_PATH,
    save_levels_to_md,
)


class EditorView(arcade.View):
    """Vista editor per piazzare e modificare livelli."""

    def __init__(self):
        super().__init__()
        self.zoom = 1.0
        self.offset_x = 0.0
        self.offset_y = 0.0

        self.tool = "select"
        self.selected_type = None
        self.selected_index = -1

        self.current_level_idx = 0
        self.level = None
        self.load_level(0)

        self.dragging = False
        self.panning = False
        self.last_pan_x = 0
        self.last_pan_y = 0
        self.last_mouse_world = (0, 0)
        self.drag_offset = (0, 0)

        # Resize con mouse su handle
        self.resize_handle = None
        self.resize_anchor = None

        self.popup_visible = False
        self.popup_inputs = {}
        self.popup_mode = "object"  # "object" oppure "level"
        self.levels = LEVELS
        self.ui_manager = arcade.gui.UIManager()
        self.last_click_time = 0.0
        self.last_click_x = 0
        self.last_click_y = 0

        self.toolbar_height = 50
        self.panel_width = 280

        # Stato degli accordion nel pannello di destra
        self.accordion_expanded = {
            "personaggi": True,
            "oggetti": True,
            "livello": True,
            "selezionato": True,
        }
        # Rettangoli cliccabili nel pannello di destra per il frame corrente
        self.panel_button_rects = []
        self.panel_scroll_y = 0.0
        self.toolbar_button_rects = []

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
        self._load_preview_textures()

        self.status_msg = ""
        self.status_timer = 0.0

    def _load_preview_textures(self):
        try:
            path = _resolve_sprite_path(SPRITE_FOLDER, "sprite_capitano_idle")
            tex = load_sprite_sheet(path)
            self._textures["capitano"] = tex[0]
        except Exception:
            self._textures["capitano"] = None

        try:
            path = _resolve_sprite_path(SPRITE_FOLDER, "sprite_ufo")
            tex = load_sprite_sheet(path)
            self._textures["ufo"] = tex[0]
        except Exception:
            self._textures["ufo"] = None

        try:
            path = _resolve_sprite_path(SPRITE_FOLDER, "sprite_portal")
            tex = load_sprite_sheet(path)
            self._textures["portal"] = tex[0]
        except Exception:
            self._textures["portal"] = None

        try:
            path = _resolve_sprite_path(SPRITE_FOLDER, "sprite_sergente_idle")
            tex = load_sprite_sheet(path)
            self._textures["sergente"] = tex[0]
        except Exception:
            self._textures["sergente"] = None

    def load_level(self, idx):
        self.current_level_idx = idx
        self.level = LEVELS[idx]
        self.selected_type = None
        self.selected_index = -1
        self.offset_x = 0
        self.offset_y = 0
        self.zoom = 1.0
        self.status_msg = f"Livello {idx + 1} caricato"
        self.status_timer = 2.0

    def screen_to_world(self, sx, sy):
        wx = sx / self.zoom + self.offset_x
        wy = sy / self.zoom + self.offset_y
        return wx, wy

    def world_to_screen(self, wx, wy):
        sx = (wx - self.offset_x) * self.zoom
        sy = (wy - self.offset_y) * self.zoom
        return sx, sy

    def on_draw(self):
        self.clear()
        w = self.window.width if self.window else WINDOW_WIDTH
        h = self.window.height if self.window else WINDOW_HEIGHT

        # Disegna mondo (coordinate schermo calcolate da world)
        self._draw_background(w, h)
        self._draw_grid(w, h)

        for i, pf in enumerate(self.level.get("platforms", [])):
            sel = self.selected_type == "platform" and self.selected_index == i
            self._draw_platform(pf, selected=sel)

        for i, sp in enumerate(self.level.get("sprites", [])):
            sel = self.selected_type == "sprite" and self.selected_index == i
            self._draw_sprite(sp, selected=sel)

        # UI in coordinate schermo
        self._draw_toolbar(w, h)
        self._draw_property_panel(w, h)

        # Popup proprietà
        if self.popup_visible:
            arcade.draw_lrbt_rectangle_filled(0, w, 0, h, (0, 0, 0, 180))
            self.ui_manager.draw()

    def _draw_grid(self, w, h):
        level_w = self.level.get("width", 1920)
        level_h = self.level.get("height", 1080)
        for x in range(0, level_w + 1, 100):
            x1, y1 = self.world_to_screen(x, 0)
            x2, y2 = self.world_to_screen(x, level_h)
            if x1 < w and x1 > 0:
                arcade.draw_line(x1, y1, x2, y2, arcade.color.DARK_GRAY, 1)
        for y in range(0, level_h + 1, 100):
            x1, y1 = self.world_to_screen(0, y)
            x2, y2 = self.world_to_screen(level_w, y)
            if y1 < h and y1 > 0:
                arcade.draw_line(x1, y1, x2, y2, arcade.color.DARK_GRAY, 1)
        # bordo livello
        l, b = self.world_to_screen(0, 0)
        r, t = self.world_to_screen(level_w, level_h)
        arcade.draw_lrbt_rectangle_outline(l, r, b, t, arcade.color.RED, 2)

    def _draw_background(self, w, h):
        bg_type = self.level.get("backgroundtype", "parallax")
        if bg_type == "image":
            img = self.level.get("backgroundimage", "")
            if img:
                try:
                    tex = arcade.load_texture(img)
                    cx, cy = self.world_to_screen(
                        self.level.get("width", 1920) / 2,
                        self.level.get("height", 1080) / 2,
                    )
                    sw = tex.width * self.zoom
                    sh = tex.height * self.zoom
                    arcade.draw_texture_rect(tex, arcade.XYWH(cx, cy, sw, sh))
                except Exception:
                    pass
        elif bg_type == "parallax":
            # Nessun rendering parallax in editor (evita confusione)
            pass
        elif bg_type == "texture":
            pfile = self.level.get("backgroundtexture", "")
            if pfile:
                try:
                    if not os.path.isabs(pfile):
                        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                        pfile = os.path.join(base_dir, pfile)
                    tex = arcade.load_texture(pfile)
                    tw = tex.width
                    th = tex.height
                    level_w = self.level.get("width", 1920)
                    level_h = self.level.get("height", 1080)
                    # Calcola i tile visibili nel viewport
                    for tile_x in range(0, int(level_w) + 1, tw):
                        for tile_y in range(0, int(level_h) + 1, th):
                            sx, sy = self.world_to_screen(tile_x, tile_y + th / 2)
                            # Disegna solo se visibile nel viewport
                            if -tw < sx < w + tw and -th < sy < h + th:
                                sw = tw * self.zoom
                                sh = th * self.zoom
                                arcade.draw_texture_rect(tex, arcade.XYWH(sx, sy, sw, sh))
                except Exception:
                    pass

    def _draw_platform(self, pf, selected=False):
        x, y = pf["x"], pf["y"]
        width, height = pf["width"], pf["height"]
        color = pf["color"]
        texture_path = pf.get("texture")
        cy = y - height / 2
        l, b = self.world_to_screen(x - width / 2, cy - height / 2)
        r, t = self.world_to_screen(x + width / 2, cy + height / 2)

        if selected:
            arcade.draw_lrbt_rectangle_filled(l - 3, r + 3, b - 3, t + 3, arcade.color.YELLOW)

        if texture_path:
            tex = None
            if not os.path.isabs(texture_path):
                base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                candidates = [
                    os.path.join(base_dir, texture_path),
                    os.path.join(base_dir, "images", texture_path),
                    os.path.join(base_dir, "sprites", texture_path),
                ]
            else:
                candidates = [texture_path]
            for candidate in candidates:
                try:
                    tex = arcade.load_texture(candidate)
                    break
                except Exception:
                    continue
            if tex is not None:
                tw_orig = tex.width
                th_orig = tex.height
                # Dimensioni personalizzate della texture in mondo (default = native)
                texture_x = pf.get("texturex")
                texture_y = pf.get("texturey")
                if texture_x is not None:
                    tw_orig = float(texture_x)
                if texture_y is not None:
                    th_orig = float(texture_y)
                tw = int(tw_orig * self.zoom)
                th = int(th_orig * self.zoom)
                screen_l = l
                screen_b = b
                screen_r = r
                screen_t = t
                yy = screen_b
                while yy < screen_t:
                    xx = screen_l
                    while xx < screen_r:
                        draw_w = min(tw, screen_r - xx)
                        draw_h = min(th, screen_t - yy)
                        arcade.draw_texture_rect(tex, arcade.LBWH(xx, yy, draw_w, draw_h))
                        xx += tw
                    yy += th
            else:
                arcade.draw_lrbt_rectangle_filled(l, r, b, t, color)
        else:
            arcade.draw_lrbt_rectangle_filled(l, r, b, t, color)

        arcade.draw_lrbt_rectangle_outline(l, r, b, t, arcade.color.WHITE, 1)
        if selected:
            # Disegna 4 handle agli angoli
            for hx, hy in [(l, t), (r, t), (l, b), (r, b)]:
                arcade.draw_lrbt_rectangle_filled(hx - 5, hx + 5, hy - 5, hy + 5, arcade.color.WHITE)
                arcade.draw_lrbt_rectangle_outline(hx - 5, hx + 5, hy - 5, hy + 5, arcade.color.BLACK, 1)

    def _draw_sprite(self, sp, selected=False):
        name = sp["name"].upper()
        x, y = sp["x"], sp["y"]
        sx, sy = self.world_to_screen(x, y)
        tex = self._textures.get(name.lower())
        if tex:
            default_w, default_h = self._get_sprite_default_dimensions(name)
            w = sp.get("width") or default_w
            h = sp.get("height") or default_h
            sw = w * self.zoom
            sh = h * self.zoom
            arcade.draw_texture_rect(tex, arcade.XYWH(sx, sy, sw, sh))
        else:
            color = arcade.color.ORANGE
            if name == "SERGENTE":
                color = arcade.color.PURPLE
            elif name == "UFO":
                color = arcade.color.GREEN
            arcade.draw_circle_filled(sx, sy, 20 * self.zoom, color)
        if selected:
            arcade.draw_circle_outline(sx, sy, 25 * self.zoom, arcade.color.YELLOW, 2)
        arcade.draw_text(name, sx - 20 * self.zoom, sy + 25 * self.zoom, arcade.color.WHITE, max(10, int(10 * self.zoom)))

    def _draw_toolbar(self, w, h):
        # Toolbar minimalista grigio scuro
        bg = (45, 45, 45, 255)
        arcade.draw_lrbt_rectangle_filled(0, w, h - self.toolbar_height, h, bg)

        x = 10
        btn_h_top = h - 5
        btn_h_bot = h - self.toolbar_height + 5

        # Select
        selected = self.tool == "select"
        self._draw_toolbar_button(x, btn_h_bot, 100, btn_h_top, "Select (1)", selected)
        self.toolbar_button_rects = [(x, btn_h_bot, x + 100, btn_h_top, "tool", "select")]

        # RUN
        run_x = x + 110
        self._draw_toolbar_button(run_x, btn_h_bot, 80, btn_h_top, "RUN (F5)", selected=False)
        self.toolbar_button_rects.append((run_x, btn_h_bot, run_x + 80, btn_h_top, "playtest", None))

        # EXIT
        exit_x = run_x + 90
        self._draw_toolbar_button(exit_x, btn_h_bot, 80, btn_h_top, "EXIT (Esc)", selected=False)
        self.toolbar_button_rects.append((exit_x, btn_h_bot, exit_x + 80, btn_h_top, "exit", None))

        # Info livello
        level = self.levels[self.current_level_idx]
        lvl_text = (
            f"Livello {self.current_level_idx + 1}/{len(LEVELS)} | "
            f"Dim: {int(level.get('width', 1920))}x{int(level.get('height', 1080))} | "
            f"Zoom {self.zoom:.1f}"
        )
        arcade.draw_text(lvl_text, w - 420, h - self.toolbar_height + 18, (220, 220, 220, 255), 12)

    def _draw_toolbar_button(self, x1, y1, w, y2, label, selected):
        """Disegna un bottone della toolbar con palette minimalista in scala di grigi."""
        x2 = x1 + w
        if selected:
            fill = (220, 220, 220, 255)
            text = (30, 30, 30, 255)
            outline = (220, 220, 220, 255)
        else:
            fill = (70, 70, 70, 255)
            text = (230, 230, 230, 255)
            outline = (120, 120, 120, 255)
        arcade.draw_lrbt_rectangle_filled(x1, x2, y1, y2, fill)
        arcade.draw_lrbt_rectangle_outline(x1, x2, y1, y2, outline, 1)
        arcade.draw_text(label, x1 + 8, y1 + 13, text, 11)

    def _draw_property_panel(self, w, h):
        """Disegna il pannello laterale destro con sezioni ad accordion in scala di grigi."""
        panel_w = min(self.panel_width, w - 20)
        panel_w = max(panel_w, 200)
        px = w - panel_w
        py_top = h - self.toolbar_height
        py_bottom = 0

        panel_bg = (35, 35, 35, 255)
        arcade.draw_lrbt_rectangle_filled(px, w, py_bottom, py_top, panel_bg)
        arcade.draw_lrbt_rectangle_outline(px, w, py_bottom, py_top, (80, 80, 80, 255), 1)

        self.panel_button_rects = []

        y = py_top - 15
        margin = 8
        bw = panel_w - margin * 2
        bx = px + margin

        if self.status_timer > 0:
            arcade.draw_text(self.status_msg, bx, y, (240, 240, 240, 255), 12)
            y -= 22

        y = self._draw_accordion_header(bx, y, bw, "PERSONE", self.accordion_expanded["personaggi"], "personaggi")
        if self.accordion_expanded["personaggi"]:
            y = self._draw_tool_button(bx, y, bw, "Capitano (5)", "capitano")
            y = self._draw_tool_button(bx, y, bw, "Sergente (6)", "sergente")
            y = self._draw_tool_button(bx, y, bw, "UFO (3)", "ufo")

        y = self._draw_accordion_header(bx, y, bw, "OGGETTI", self.accordion_expanded["oggetti"], "oggetti")
        if self.accordion_expanded["oggetti"]:
            y = self._draw_tool_button(bx, y, bw, "Piattaforma (2)", "platform")
            y = self._draw_tool_button(bx, y, bw, "Portale (4)", "portal")

        y = self._draw_accordion_header(bx, y, bw, "LIVELLO", self.accordion_expanded["livello"], "livello")
        if self.accordion_expanded["livello"]:
            level = self.levels[self.current_level_idx]
            y = self._draw_panel_text(bx, y, "ID: " + str(level.get("id", self.current_level_idx + 1)))
            y = self._draw_panel_text(bx, y, "W: " + str(int(level.get("width", 1920))))
            y = self._draw_panel_text(bx, y, "H: " + str(int(level.get("height", 1080))))
            y = self._draw_panel_text(bx, y, "Bg: " + str(level.get("backgroundtype", "parallax")))
            y = self._draw_panel_action_button(bx, y, bw, "Modifica (L)", "edit_level")

        y = self._draw_accordion_header(bx, y, bw, "SELEZIONATO", self.accordion_expanded["selezionato"], "selezionato")
        if self.accordion_expanded["selezionato"]:
            if self.selected_type is None:
                y = self._draw_panel_text(bx, y, "Nessuna selezione", color=(140, 140, 140, 255))
            else:
                obj = self._get_selected_obj()
                if obj:
                    y = self._draw_selected_properties(bx, y, bw, obj)
                else:
                    y = self._draw_panel_text(bx, y, "Nessuna selezione", color=(140, 140, 140, 255))

        y -= 8
        y = self._draw_panel_text(bx, y, "SCORCIATOIE", color=(240, 240, 240, 255), bold=True)
        y = self._draw_panel_text(bx, y, "1 Select  2-6 Tool")
        y = self._draw_panel_text(bx, y, "E edit  Del elimina")
        y = self._draw_panel_text(bx, y, "Ctrl+S salva  F5 test")

    def _draw_accordion_header(self, x, y, w, title, expanded, tag):
        """Header accordion minimalista in scala di grigi."""
        h = 26
        by = y - h
        if expanded:
            fill = (70, 70, 70, 255)
            text = (255, 255, 255, 255)
        else:
            fill = (55, 55, 55, 255)
            text = (200, 200, 200, 255)
        arcade.draw_lrbt_rectangle_filled(x, x + w, by, y, fill)
        arcade.draw_lrbt_rectangle_outline(x, x + w, by, y, (90, 90, 90, 255), 1)
        arrow = "v " if expanded else "> "
        arcade.draw_text(arrow + title, x + 8, by + 7, text, 13, bold=True)
        self.panel_button_rects.append((x, by, x + w, y, "accordion", tag))
        return by - 6

    def _draw_tool_button(self, x, y, w, label, tool_name):
        """Bottone tool con palette sobria in scala di grigi."""
        h = 28
        by = y - h
        selected = self.tool == tool_name
        if selected:
            fill = (180, 180, 180, 255)
            text = (20, 20, 20, 255)
            outline = (220, 220, 220, 255)
        else:
            fill = (50, 50, 50, 255)
            text = (230, 230, 230, 255)
            outline = (80, 80, 80, 255)
        arcade.draw_lrbt_rectangle_filled(x, x + w, by, y, fill)
        arcade.draw_lrbt_rectangle_outline(x, x + w, by, y, outline, 1)
        arcade.draw_text(label, x + 8, by + 7, text, 12)
        self.panel_button_rects.append((x, by, x + w, y, "tool", tool_name))
        return by - 4

    def _draw_panel_action_button(self, x, y, w, label, action):
        """Bottone azione minimalista."""
        h = 26
        by = y - h
        fill = (70, 70, 70, 255)
        text = (255, 255, 255, 255)
        outline = (120, 120, 120, 255)
        arcade.draw_lrbt_rectangle_filled(x, x + w, by, y, fill)
        arcade.draw_lrbt_rectangle_outline(x, x + w, by, y, outline, 1)
        arcade.draw_text(label, x + 8, by + 6, text, 12)
        self.panel_button_rects.append((x, by, x + w, y, "action", action))
        return by - 4

    def _draw_panel_text(self, x, y, text, color=(220, 220, 220, 255), bold=False):
        arcade.draw_text(text, x + 8, y - 14, color, 11, bold=bold)
        return y - 16

    def _draw_selected_properties(self, x, y, w, obj):
        if self.selected_type == "platform":
            y = self._draw_panel_text(x, y, "Tipo: PIATTAFORMA", color=(240, 240, 240, 255), bold=True)
            y = self._draw_panel_text(x, y, "X: " + str(int(obj["x"])))
            y = self._draw_panel_text(x, y, "Y: " + str(int(obj["y"])) + " (superiore)")
            y = self._draw_panel_text(x, y, "W: " + str(int(obj["width"])))
            y = self._draw_panel_text(x, y, "H: " + str(int(obj["height"])))
            color_name = self._color_to_name(obj["color"])
            y = self._draw_panel_text(x, y, "Colore: " + color_name)
            if obj.get("texture"):
                y = self._draw_panel_text(x, y, "Texture: " + str(obj["texture"]))
                y = self._draw_panel_text(x, y, "TextureW: " + str(obj.get("texturex", "auto")))
                y = self._draw_panel_text(x, y, "TextureH: " + str(obj.get("texturey", "auto")))
            y = self._draw_panel_action_button(x, y, w, "Modifica (E)", "edit_object")
        elif self.selected_type == "sprite":
            name = obj.get("name", "")
            y = self._draw_panel_text(x, y, "Tipo: " + name, color=(240, 240, 240, 255), bold=True)
            y = self._draw_panel_text(x, y, "X: " + str(int(obj["x"])))
            y = self._draw_panel_text(x, y, "Y: " + str(int(obj["y"])))
            dw, dh = self._get_sprite_default_dimensions(name)
            wv = obj.get("width") or dw
            hv = obj.get("height") or dh
            y = self._draw_panel_text(x, y, "W: " + str(int(wv)))
            y = self._draw_panel_text(x, y, "H: " + str(int(hv)))
            if name.upper() == "PORTAL":
                y = self._draw_panel_text(x, y, "Goto: " + str(obj.get("extra", "-")))
            y = self._draw_panel_action_button(x, y, w, "Modifica (E)", "edit_object")
        return y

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

    def on_mouse_press(self, x, y, button, modifiers):
        if self.popup_visible:
            return
        w = self.window.width if self.window else WINDOW_WIDTH
        h = self.window.height if self.window else WINDOW_HEIGHT

        if y > h - self.toolbar_height:
            self._handle_toolbar_click(x, y, w, h)
            return

        panel_w = min(self.panel_width, w - 20)
        panel_w = max(panel_w, 200)
        if x > w - panel_w and y < h - self.toolbar_height:
            self._handle_panel_click(x, y)
            return

        wx, wy = self.screen_to_world(x, y)
        self.last_mouse_world = (wx, wy)

        if button == arcade.MOUSE_BUTTON_LEFT:
            if self.tool == "select":
                import time
                now = time.time()
                is_double_click = (now - self.last_click_time) < 0.35 and abs(x - self.last_click_x) < 10 and abs(y - self.last_click_y) < 10
                self.last_click_time = now
                self.last_click_x = x
                self.last_click_y = y

                # Prima controlla se c'e' un handle della piattaforma selezionata
                handle = self._pick_handle(wx, wy)
                if handle:
                    obj = self._get_selected_obj()
                    if obj:
                        self.resize_handle = handle
                        self.resize_anchor = {
                            "x": obj["x"], "y": obj["y"],
                            "width": obj["width"], "height": obj["height"],
                        }
                        self.dragging = True
                        return
                found = self._pick_object(wx, wy)
                if found:
                    self.selected_type, self.selected_index = found
                    if is_double_click:
                        self._open_properties_popup()
                        return
                    self.dragging = True
                    obj = self._get_selected_obj()
                    if obj:
                        self.drag_offset = (obj["x"] - wx, obj["y"] - wy)
                else:
                    self.selected_type = None
                    self.selected_index = -1
                    self.panning = True
                    self.last_pan_x = x
                    self.last_pan_y = y
            else:
                self._create_object_at(wx, wy, self.tool)
                self.dragging = True
                obj = self._get_selected_obj()
                if obj:
                    self.drag_offset = (obj["x"] - wx, obj["y"] - wy)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.popup_visible:
            return
        if self.panning:
            self.offset_x -= (x - self.last_pan_x) / self.zoom
            self.offset_y -= (y - self.last_pan_y) / self.zoom
            self.last_pan_x = x
            self.last_pan_y = y
            return
        if not self.dragging:
            return
        wx, wy = self.screen_to_world(x, y)

        if self.resize_handle:
            obj = self._get_selected_obj()
            if obj and self.resize_anchor:
                ax = self.resize_anchor["x"]
                ay = self.resize_anchor["y"]
                aw = self.resize_anchor["width"]
                ah = self.resize_anchor["height"]

                if self.resize_handle == "br":
                    anchor_x = ax - aw / 2  # left fisso
                    anchor_y = ay              # top fisso
                    new_w = max(10, wx - anchor_x)
                    new_h = max(5, anchor_y - wy)
                    obj["width"] = new_w
                    obj["height"] = new_h
                    obj["x"] = anchor_x + new_w / 2
                    obj["y"] = anchor_y
                elif self.resize_handle == "bl":
                    anchor_x = ax + aw / 2  # right fisso
                    anchor_y = ay              # top fisso
                    new_w = max(10, anchor_x - wx)
                    new_h = max(5, anchor_y - wy)
                    obj["width"] = new_w
                    obj["height"] = new_h
                    obj["x"] = anchor_x - new_w / 2
                    obj["y"] = anchor_y
                elif self.resize_handle == "tr":
                    anchor_x = ax - aw / 2  # left fisso
                    anchor_y = ay - ah       # bottom fisso
                    new_w = max(10, wx - anchor_x)
                    clamped_wy = max(anchor_y + 5, wy)
                    new_h = clamped_wy - anchor_y
                    obj["width"] = new_w
                    obj["height"] = new_h
                    obj["x"] = anchor_x + new_w / 2
                    obj["y"] = clamped_wy
                elif self.resize_handle == "tl":
                    anchor_x = ax + aw / 2  # right fisso
                    anchor_y = ay - ah       # bottom fisso
                    new_w = max(10, anchor_x - wx)
                    clamped_wy = max(anchor_y + 5, wy)
                    new_h = clamped_wy - anchor_y
                    obj["width"] = new_w
                    obj["height"] = new_h
                    obj["x"] = anchor_x - new_w / 2
                    obj["y"] = clamped_wy
            return

        obj = self._get_selected_obj()
        if obj:
            obj["x"] = wx + self.drag_offset[0]
            obj["y"] = wy + self.drag_offset[1]

    def on_mouse_release(self, x, y, button, modifiers):
        if self.popup_visible:
            return
        self.dragging = False
        self.panning = False
        self.resize_handle = None
        self.resize_anchor = None

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.popup_visible:
            return
        if scroll_y == 0:
            return
        wx, wy = self.screen_to_world(x, y)
        if scroll_y > 0:
            new_zoom = min(self.zoom * 1.15, 5.0)
        else:
            new_zoom = max(self.zoom / 1.15, 0.1)
        self.offset_x = wx - x / new_zoom
        self.offset_y = wy - y / new_zoom
        self.zoom = new_zoom

    def _handle_toolbar_click(self, x, y, w, h):
        for rect in self.toolbar_button_rects:
            x1, y1, x2, y2, action, data = rect
            if x1 <= x <= x2 and y1 <= y <= y2:
                if action == "tool":
                    self.tool = data
                elif action == "playtest":
                    self.playtest()
                elif action == "exit":
                    self.window.close()
                return

    def _handle_panel_click(self, x, y):
        """Gestisce click su header, tool button e action button del pannello ad accordion."""
        for rect in self.panel_button_rects:
            x1, y1, x2, y2, action, data = rect
            if x1 <= x <= x2 and y1 <= y <= y2:
                if action == "accordion":
                    self.accordion_expanded[data] = not self.accordion_expanded[data]
                elif action == "tool":
                    self.tool = data
                elif action == "action":
                    if data == "edit_level":
                        self._open_level_properties_popup()
                    elif data == "edit_object":
                        self._open_properties_popup()
                return

    def _pick_handle(self, wx, wy):
        """Restituisce il nome del handle (tl, tr, bl, br) se il click e' su un angolo della piattaforma selezionata."""
        if self.selected_type != "platform":
            return None
        platforms = self.level.get("platforms", [])
        if not (0 <= self.selected_index < len(platforms)):
            return None
        pf = platforms[self.selected_index]
        x, y, w, h = pf["x"], pf["y"], pf["width"], pf["height"]
        # Angoli in world
        corners = {
            "tl": (x - w / 2, y),
            "tr": (x + w / 2, y),
            "bl": (x - w / 2, y - h),
            "br": (x + w / 2, y - h),
        }
        # Tolleranza in world: 12 pixel schermo convertiti in world
        tol = 12 / self.zoom
        for name, (cx, cy) in corners.items():
            if math.hypot(wx - cx, wy - cy) <= tol:
                return name
        return None

    def _pick_object(self, wx, wy):
        for i, pf in enumerate(self.level.get("platforms", [])):
            half_w = pf["width"] / 2
            half_h = pf["height"] / 2
            cy = pf["y"] - pf["height"] / 2
            if (
                pf["x"] - half_w - 5 <= wx <= pf["x"] + half_w + 5
                and cy - half_h - 5 <= wy <= cy + half_h + 5
            ):
                return ("platform", i)
        for i, sp in enumerate(self.level.get("sprites", [])):
            if math.hypot(sp["x"] - wx, sp["y"] - wy) < 45:
                return ("sprite", i)
        return None

    def _create_object_at(self, wx, wy, tool):
        if tool == "platform":
            _, color_val = self.platform_colors[1]  # RED default
            new_pf = {"x": wx, "y": wy, "width": 200, "height": 20, "color": color_val}
            self.level.setdefault("platforms", []).append(new_pf)
            self.selected_type = "platform"
            self.selected_index = len(self.level["platforms"]) - 1
        elif tool == "ufo":
            new_sp = {"name": "UFO", "x": wx, "y": wy}
            self.level.setdefault("sprites", []).append(new_sp)
            self.selected_type = "sprite"
            self.selected_index = len(self.level["sprites"]) - 1
        elif tool == "portal":
            new_sp = {"name": "PORTAL", "x": wx, "y": wy, "extra": "1"}
            self.level.setdefault("sprites", []).append(new_sp)
            self.selected_type = "sprite"
            self.selected_index = len(self.level["sprites"]) - 1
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
        elif tool == "sergente":
            new_sp = {"name": "SERGENTE", "x": wx, "y": wy}
            self.level.setdefault("sprites", []).append(new_sp)
            self.selected_type = "sprite"
            self.selected_index = len(self.level["sprites"]) - 1

    def on_key_press(self, key, modifiers):
        if self.popup_visible:
            if key == arcade.key.ESCAPE:
                self._close_properties_popup()
                return
            if key == arcade.key.ENTER or key == arcade.key.RETURN:
                if self.popup_mode == "level":
                    self._apply_level_properties()
                else:
                    self._apply_properties()
                return
            # Lascia che l'ui_manager gestisca gli altri tasti (input text)
            return

        if key == arcade.key.S and (modifiers & arcade.key.MOD_CTRL):
            self.save_level()
            return
        if key == arcade.key.E:
            self._open_properties_popup()
            return
        if key == arcade.key.L:
            self._open_level_properties_popup()
            return
        if key == arcade.key.DELETE:
            self.delete_selected()
            return
        if key == arcade.key.ESCAPE:
            self.window.close()
            return
        if key == arcade.key.F5:
            self.playtest()
            return
        if key == arcade.key.PAGEUP:
            if self.current_level_idx > 0:
                self.load_level(self.current_level_idx - 1)
            return
        elif key == arcade.key.PAGEDOWN:
            if self.current_level_idx < len(LEVELS) - 1:
                self.load_level(self.current_level_idx + 1)
            return

        if key == arcade.key.KEY_1:
            self.tool = "select"
        elif key == arcade.key.KEY_2:
            self.tool = "platform"
        elif key == arcade.key.KEY_3:
            self.tool = "ufo"
        elif key == arcade.key.KEY_4:
            self.tool = "portal"
        elif key == arcade.key.KEY_5:
            self.tool = "capitano"
        elif key == arcade.key.KEY_6:
            self.tool = "sergente"

        if key == arcade.key.EQUAL or key == arcade.key.PLUS:
            self.zoom = min(self.zoom * 1.2, 5.0)
        elif key == arcade.key.MINUS:
            self.zoom = max(self.zoom / 1.2, 0.1)

        obj = self._get_selected_obj()
        if obj is None:
            pan_speed = 50 / self.zoom
            if key == arcade.key.LEFT:
                self.offset_x -= pan_speed
            elif key == arcade.key.RIGHT:
                self.offset_x += pan_speed
            elif key == arcade.key.UP:
                self.offset_y += pan_speed
            elif key == arcade.key.DOWN:
                self.offset_y -= pan_speed
            return

        delta = 1 if modifiers & arcade.key.MOD_SHIFT else 10

        if self.selected_type == "platform":
            if key == arcade.key.LEFT:
                obj["x"] -= delta
            elif key == arcade.key.RIGHT:
                obj["x"] += delta
            elif key == arcade.key.UP:
                obj["y"] += delta
            elif key == arcade.key.DOWN:
                obj["y"] -= delta
            elif key == arcade.key.A:
                obj["width"] = max(10, obj["width"] - delta)
            elif key == arcade.key.D:
                obj["width"] = max(10, obj["width"] + delta)
            elif key == arcade.key.W:
                obj["height"] = max(5, obj["height"] - delta)
            elif key == arcade.key.S:
                obj["height"] = max(5, obj["height"] + delta)
            elif key == arcade.key.C:
                self._cycle_platform_color(obj)
        elif self.selected_type == "sprite":
            if key == arcade.key.LEFT:
                obj["x"] -= delta
            elif key == arcade.key.RIGHT:
                obj["x"] += delta
            elif key == arcade.key.UP:
                obj["y"] += delta
            elif key == arcade.key.DOWN:
                obj["y"] -= delta
            elif key == arcade.key.G:
                if obj["name"].upper() == "PORTAL":
                    current = obj.get("extra", "")
                    try:
                        val = int(current) if current else 1
                        new_val = val + 1
                        if new_val > len(LEVELS):
                            new_val = 1
                        obj["extra"] = str(new_val)
                    except ValueError:
                        obj["extra"] = "1"
                    self.status_msg = f"Portal goto: {obj['extra']}"
                    self.status_timer = 2.0

    def _cycle_platform_color(self, obj):
        colors = self.platform_colors
        current = obj["color"]
        idx = -1
        for i, (name, val) in enumerate(colors):
            if isinstance(current, tuple) and isinstance(val, tuple):
                if current == val:
                    idx = i
                    break
            elif hasattr(current, "__len__") and hasattr(val, "__len__"):
                if tuple(current[:3]) == tuple(val[:3]):
                    idx = i
                    break
        new_idx = (idx + 1) % len(colors)
        obj["color"] = colors[new_idx][1]
        self.status_msg = f"Color: {colors[new_idx][0]}"
        self.status_timer = 2.0

    def delete_selected(self):
        if self.selected_type == "platform":
            platforms = self.level.get("platforms", [])
            if 0 <= self.selected_index < len(platforms):
                del platforms[self.selected_index]
                self.selected_type = None
                self.selected_index = -1
                self.status_msg = "Piattaforma eliminata"
                self.status_timer = 2.0
        elif self.selected_type == "sprite":
            sprites = self.level.get("sprites", [])
            if 0 <= self.selected_index < len(sprites):
                del sprites[self.selected_index]
                self.selected_type = None
                self.selected_index = -1
                self.status_msg = "Sprite eliminato"
                self.status_timer = 2.0

    def save_level(self):
        try:
            save_levels_to_md(SETTINGS_MD_PATH, LEVELS)
            self.status_msg = "Salvato!"
            self.status_timer = 3.0
        except Exception as e:
            self.status_msg = f"Errore save: {e}"
            self.status_timer = 3.0

    def playtest(self):
        import subprocess
        import sys
        import os
        try:
            save_levels_to_md(SETTINGS_MD_PATH, LEVELS)
            # Avvia game.py come processo separato per evitare
            # di esaurire lo spazio nel texture atlas condiviso
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            game_py = os.path.join(base_dir, "game.py")
            subprocess.Popen([sys.executable, game_py, "--level", str(self.current_level_idx)])
        except Exception as e:
            self.status_msg = f"Errore playtest: {e}"
            self.status_timer = 5.0

    def _get_sprite_default_dimensions(self, name):
        """Restituisce (width, height) di default per un tipo di sprite."""
        name_upper = name.upper()
        if name_upper == "CAPITANO":
            cap = config.SPRITES.get("capitano", {})
            return float(cap.get("width", 100)), float(cap.get("height", 100))
        elif name_upper == "UFO":
            ufo = config.SPRITES.get("ufo", {})
            return float(ufo.get("width", 96)), float(ufo.get("height", 96))
        elif name_upper == "PORTAL":
            tex = self._textures.get("portal")
            if tex:
                return float(tex.width), float(tex.height)
            return 100.0, 100.0
        elif name_upper == "SERGENTE":
            sergente_cfg = config.SPRITES.get("sergente", {})
            return float(sergente_cfg.get("width", 100)), float(sergente_cfg.get("height", 100))
        return 100.0, 100.0

    def _open_properties_popup(self):
        if self.selected_type is None:
            return
        obj = self._get_selected_obj()
        if obj is None:
            return

        self.popup_mode = "object"
        self.popup_visible = True
        self.popup_inputs = {}
        self.ui_manager.clear()

        w = self.window.width if self.window else WINDOW_WIDTH
        h = self.window.height if self.window else WINDOW_HEIGHT

        popup_w = 360
        popup_h = 360
        base_x = (w - popup_w) / 2 + 20
        base_y = (h + popup_h) / 2 - 40
        row_h = 45

        title = arcade.gui.UILabel(
            text=f"Proprietà {self.selected_type.upper()}",
            x=base_x, y=base_y + 10,
            text_color=arcade.color.WHITE,
            font_size=14,
            bold=True,
            width=popup_w - 40,
        )
        self.ui_manager.add(title)

        fields = []
        if self.selected_type == "platform":
            fields = [
                ("x", "X:", str(int(obj["x"]))),
                ("y", "Y:", str(int(obj["y"]))),
                ("width", "Width:", str(int(obj["width"]))),
                ("height", "Height:", str(int(obj["height"]))),
                ("color", "Color:", self._color_to_name(obj["color"])),
                ("texture", "Texture:", obj.get("texture", "")),
                ("texturex", "TextureW:", str(obj.get("texturex", ""))),
                ("texturey", "TextureH:", str(obj.get("texturey", ""))),
            ]
        elif self.selected_type == "sprite":
            default_w, default_h = self._get_sprite_default_dimensions(obj["name"])
            w_val = obj.get("width")
            h_val = obj.get("height")
            if not w_val or w_val == 0:
                w_val = default_w
            if not h_val or h_val == 0:
                h_val = default_h
            fields = [
                ("name", "Name:", obj["name"]),
                ("x", "X:", str(int(obj["x"]))),
                ("y", "Y:", str(int(obj["y"]))),
                ("width", "Width:", str(int(w_val))),
                ("height", "Height:", str(int(h_val))),
            ]
            if obj["name"].upper() == "PORTAL":
                fields.append(("extra", "Goto:", obj.get("extra", "")))

        for i, (key, label, value) in enumerate(fields):
            y_pos = base_y - 30 - i * row_h

            lbl = arcade.gui.UILabel(
                text=label, x=base_x, y=y_pos,
                text_color=arcade.color.WHITE, font_size=12,
                width=80, height=25,
            )
            self.ui_manager.add(lbl)

            inp = arcade.gui.UIInputText(
                x=base_x + 90, y=y_pos - 3,
                width=200, height=28,
                text=value,
                font_size=12,
                text_color=arcade.color.WHITE,
                border_color=arcade.color.GRAY,
            )
            self.ui_manager.add(inp)
            self.popup_inputs[key] = inp

        btn_y = base_y - 30 - len(fields) * row_h - 20

        apply_btn = arcade.gui.UIFlatButton(
            text="Applica", x=base_x + 30, y=btn_y,
            width=100, height=30,
        )
        apply_btn.on_click = self._apply_properties
        self.ui_manager.add(apply_btn)

        cancel_btn = arcade.gui.UIFlatButton(
            text="Annulla", x=base_x + 150, y=btn_y,
            width=100, height=30,
        )
        cancel_btn.on_click = self._close_properties_popup
        self.ui_manager.add(cancel_btn)

        self.ui_manager.enable()

    def _close_properties_popup(self, event=None):
        self.popup_visible = False
        self.popup_inputs = {}
        self.ui_manager.clear()
        self.ui_manager.disable()

    def _apply_properties(self, event=None):
        if not self.popup_inputs:
            self._close_properties_popup()
            return

        obj = self._get_selected_obj()
        if obj is None:
            self._close_properties_popup()
            return

        try:
            if self.selected_type == "platform":
                if "x" in self.popup_inputs:
                    obj["x"] = float(self.popup_inputs["x"].text)
                if "y" in self.popup_inputs:
                    obj["y"] = float(self.popup_inputs["y"].text)
                if "width" in self.popup_inputs:
                    obj["width"] = max(10, float(self.popup_inputs["width"].text))
                if "height" in self.popup_inputs:
                    obj["height"] = max(5, float(self.popup_inputs["height"].text))
                if "color" in self.popup_inputs:
                    color_name = self.popup_inputs["color"].text.strip().upper()
                    if color_name == "TRANSPARENT":
                        obj["color"] = (0, 0, 0, 0)
                    else:
                        found = False
                        for name, val in self.platform_colors:
                            if name == color_name:
                                obj["color"] = val
                                found = True
                                break
                        if not found:
                            c = getattr(arcade.color, color_name, None)
                            if c:
                                obj["color"] = c
                if "texture" in self.popup_inputs:
                    tex = self.popup_inputs["texture"].text.strip()
                    if tex:
                        obj["texture"] = tex
                    elif "texture" in obj:
                        del obj["texture"]
                if "texturex" in self.popup_inputs:
                    val = self.popup_inputs["texturex"].text.strip()
                    if val:
                        obj["texturex"] = float(val)
                    elif "texturex" in obj:
                        del obj["texturex"]
                if "texturey" in self.popup_inputs:
                    val = self.popup_inputs["texturey"].text.strip()
                    if val:
                        obj["texturey"] = float(val)
                    elif "texturey" in obj:
                        del obj["texturey"]
            elif self.selected_type == "sprite":
                if "x" in self.popup_inputs:
                    obj["x"] = float(self.popup_inputs["x"].text)
                if "y" in self.popup_inputs:
                    obj["y"] = float(self.popup_inputs["y"].text)
                if "width" in self.popup_inputs:
                    obj["width"] = float(self.popup_inputs["width"].text)
                if "height" in self.popup_inputs:
                    obj["height"] = float(self.popup_inputs["height"].text)
                if "extra" in self.popup_inputs:
                    obj["extra"] = self.popup_inputs["extra"].text.strip()

            self.status_msg = "Proprietà aggiornate"
            self.status_timer = 2.0
        except ValueError:
            self.status_msg = "Valore non valido"
            self.status_timer = 2.0

        self._close_properties_popup()

    def _open_level_properties_popup(self):
        """Apre un popup per modificare width, height e background del livello corrente."""
        self.popup_mode = "level"
        self.popup_visible = True
        self.popup_inputs = {}
        self.ui_manager.clear()

        w = self.window.width if self.window else WINDOW_WIDTH
        h = self.window.height if self.window else WINDOW_HEIGHT

        popup_w = 420
        popup_h = 420
        base_x = (w - popup_w) / 2 + 20
        base_y = (h + popup_h) / 2 - 40
        row_h = 45

        title = arcade.gui.UILabel(
            text=f"Proprieta' Livello {self.current_level_idx + 1}",
            x=base_x, y=base_y + 10,
            text_color=arcade.color.WHITE,
            font_size=14,
            bold=True,
            width=popup_w - 40,
        )
        self.ui_manager.add(title)

        level = self.level
        parallax = "\n".join(level.get("parallaximages", []))
        fields = [
            ("width", "Width:", str(int(level.get("width", 1920)))),
            ("height", "Height:", str(int(level.get("height", 1080)))),
            ("backgroundtype", "BgType:", level.get("backgroundtype", "parallax")),
            ("backgroundimage", "BgImage:", level.get("backgroundimage", "")),
            ("backgroundtexture", "BgTexture:", level.get("backgroundtexture", "")),
            ("parallaximages", "Parallax:", parallax),
        ]

        for i, (key, label, value) in enumerate(fields):
            y_pos = base_y - 30 - i * row_h

            lbl = arcade.gui.UILabel(
                text=label, x=base_x, y=y_pos,
                text_color=arcade.color.WHITE, font_size=12,
                width=100, height=25,
            )
            self.ui_manager.add(lbl)

            multiline = key == "parallaximages"
            inp_h = 70 if multiline else 28
            inp = arcade.gui.UIInputText(
                x=base_x + 110, y=y_pos - 3,
                width=250, height=inp_h,
                text=value,
                font_size=12,
                text_color=arcade.color.WHITE,
                border_color=arcade.color.GRAY,
                multiline=multiline,
            )
            self.ui_manager.add(inp)
            self.popup_inputs[key] = inp

        btn_y = base_y - 30 - len(fields) * row_h - 30

        apply_btn = arcade.gui.UIFlatButton(
            text="Applica", x=base_x + 50, y=btn_y,
            width=100, height=30,
        )
        apply_btn.on_click = self._apply_level_properties
        self.ui_manager.add(apply_btn)

        cancel_btn = arcade.gui.UIFlatButton(
            text="Annulla", x=base_x + 200, y=btn_y,
            width=100, height=30,
        )
        cancel_btn.on_click = self._close_properties_popup
        self.ui_manager.add(cancel_btn)

        self.ui_manager.enable()

    def _apply_level_properties(self, event=None):
        if not self.popup_inputs or self.popup_mode != "level":
            self._close_properties_popup()
            return

        level = self.level
        try:
            if "width" in self.popup_inputs:
                level["width"] = max(100, int(self.popup_inputs["width"].text))
            if "height" in self.popup_inputs:
                level["height"] = max(100, int(self.popup_inputs["height"].text))
            if "backgroundtype" in self.popup_inputs:
                level["backgroundtype"] = self.popup_inputs["backgroundtype"].text.strip() or "parallax"
            if "backgroundimage" in self.popup_inputs:
                val = self.popup_inputs["backgroundimage"].text.strip()
                if val:
                    level["backgroundimage"] = val
                elif "backgroundimage" in level:
                    del level["backgroundimage"]
            if "backgroundtexture" in self.popup_inputs:
                val = self.popup_inputs["backgroundtexture"].text.strip()
                if val:
                    level["backgroundtexture"] = val
                elif "backgroundtexture" in level:
                    del level["backgroundtexture"]
            if "parallaximages" in self.popup_inputs:
                raw = self.popup_inputs["parallaximages"].text
                imgs = [line.strip() for line in raw.splitlines() if line.strip()]
                if imgs:
                    level["parallaximages"] = imgs
                elif "parallaximages" in level:
                    del level["parallaximages"]

            self.status_msg = "Proprieta' livello aggiornate"
            self.status_timer = 2.0
        except ValueError:
            self.status_msg = "Valore non valido"
            self.status_timer = 2.0

        self._close_properties_popup()

    def update(self, delta_time):
        if self.status_timer > 0:
            self.status_timer -= delta_time
        if self.popup_visible:
            self.ui_manager.on_update(delta_time)
