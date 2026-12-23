"""Editor di livelli basato su Dear PyGui.

L'editor e' una finestra separata rispetto al gioco. Legge e scrive
``settings.md`` usando le stesse strutture del modulo ``classes.config``.
"""

import os
import sys
import subprocess

import dearpygui.dearpygui as dpg
import arcade

# Aggiunge la cartella del progetto al path in modo da importare classes
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _BASE_DIR)

from classes import config


class LevelEditor:
    """Editor di livelli con interfaccia Dear PyGui."""

    def __init__(self):
        self.levels = config.LEVELS
        self.current_level_idx = 0

        self.tool = "select"
        self.selected_type = None
        self.selected_index = -1

        self.pan_x = 0.0
        self.pan_y = 0.0
        self.zoom = 1.0

        self.dragging = False

        self.status_msg = "Pronto"
        self.last_status_msg = ""

        self.platform_colors = [
            ("GRAY", arcade.color.GRAY),
            ("RED", arcade.color.RED),
            ("GREEN", arcade.color.GREEN),
            ("BLUE", arcade.color.BLUE),
            ("YELLOW", arcade.color.YELLOW),
            ("ORANGE", arcade.color.ORANGE),
            ("PURPLE", arcade.color.PURPLE),
            ("CYAN", arcade.color.CYAN),
            ("BLACK", arcade.color.BLACK),
            ("WHITE", arcade.color.WHITE),
            ("TRANSPARENT", (0, 0, 0, 0)),
        ]

        self.canvas_tag = "canvas_drawlist"
        self.canvas_window_tag = "canvas_window"
        self.status_tag = "status_text"

        self._build_ui()

    # ------------------------------------------------------------------
    # Coordinate
    # ------------------------------------------------------------------
    def _canvas_size(self):
        return dpg.get_item_rect_size(self.canvas_window_tag)

    def _canvas_pos(self):
        return dpg.get_item_pos(self.canvas_window_tag)

    def world_to_screen(self, wx, wy):
        cw, ch = self._canvas_size()
        sx = (wx - self.pan_x) * self.zoom
        sy = ch - (wy - self.pan_y) * self.zoom
        return sx, sy

    def screen_to_world(self, sx, sy):
        cw, ch = self._canvas_size()
        wx = sx / self.zoom + self.pan_x
        wy = (ch - sy) / self.zoom + self.pan_y
        return wx, wy

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self):
        dpg.create_context()

        with dpg.window(label="Capitano Level Editor (DPG)", tag="main_window", no_close=True):
            with dpg.menu_bar():
                with dpg.menu(label="File"):
                    dpg.add_menu_item(label="Salva (Ctrl+S)", callback=self._save)
                    dpg.add_menu_item(label="Playtest (F5)", callback=self._playtest)
                    dpg.add_separator()
                    dpg.add_menu_item(label="Esci", callback=self._exit)
                with dpg.menu(label="Livello"):
                    dpg.add_menu_item(label="Precedente", callback=self._prev_level)
                    dpg.add_menu_item(label="Successivo", callback=self._next_level)

            with dpg.group(horizontal=True):
                self._build_left_panel(width=260)
                with dpg.child_window(
                    label="Canvas",
                    tag=self.canvas_window_tag,
                    width=900,
                    height=-1,
                    no_scrollbar=True,
                    no_scroll_with_mouse=True,
                ):
                    cw, ch = self._canvas_size() or (900, 700)
                    dpg.add_drawlist(
                        width=cw,
                        height=ch,
                        tag=self.canvas_tag,
                        parent=self.canvas_window_tag,
                    )
                self._build_right_panel(width=260)

            dpg.add_separator()
            dpg.add_text(self.status_msg, tag=self.status_tag)

        with dpg.handler_registry():
            dpg.add_key_press_handler(key=dpg.mvKey_S, callback=self._on_key_press)
            dpg.add_key_press_handler(key=dpg.mvKey_F5, callback=self._on_key_press)
            dpg.add_key_press_handler(key=dpg.mvKey_Prior, callback=self._on_key_press)
            dpg.add_key_press_handler(key=dpg.mvKey_Next, callback=self._on_key_press)

        dpg.create_viewport(
            title="Capitano Level Editor - Dear PyGui",
            width=1600,
            height=900,
        )
        dpg.setup_dearpygui()
        dpg.show_viewport()

    def _build_left_panel(self, width):
        with dpg.child_window(width=width, height=-1):
            dpg.add_text("TOOL ATTIVO", color=(150, 200, 255, 255))
            dpg.add_text(self.tool.upper(), tag="active_tool_label", color=(255, 255, 255, 255))
            dpg.add_separator()
            self._accordion("PERSONAGGI", [
                ("Capitano", "capitano"),
                ("Sergente", "sergente"),
                ("UFO", "ufo"),
            ])
            self._accordion("OGGETTI", [
                ("Piattaforma", "platform"),
                ("Portale", "portal"),
            ])
            self._accordion("LIVELLO", [], level_controls=True)
            dpg.add_separator()
            dpg.add_button(label="Reset Pan/Zoom", callback=lambda: self._reset_view())
            dpg.add_text("Mouse: pan con drag vuoto\nScroll: zoom", color=(180, 180, 180, 255))

    def _accordion(self, title, items, level_controls=False):
        open_state = True
        content_tag = f"acc_content_{title}"
        arrow_tag = f"acc_arrow_{title}"

        def toggle():
            nonlocal open_state
            open_state = not open_state
            dpg.configure_item(content_tag, show=open_state)
            dpg.set_value(arrow_tag, "v " if open_state else "> ")

        with dpg.group():
            with dpg.group(horizontal=True):
                dpg.add_button(
                    label=f"v {title}",
                    tag=arrow_tag,
                    width=230,
                    callback=toggle,
                )
        with dpg.group(tag=content_tag, show=True):
            for label, tool in items:
                dpg.add_button(
                    label=f"  {label}",
                    width=230,
                    callback=lambda s, a, u: self._set_tool(u),
                    user_data=tool,
                )
            if level_controls:
                dpg.add_button(label="  Seleziona livello", callback=self._show_level_selector)


    def _build_right_panel(self, width):
        with dpg.child_window(tag="right_panel", width=width, height=-1):
            dpg.add_text("PROPRIETA", color=(150, 200, 255, 255))
            dpg.add_separator()
            with dpg.group(tag="properties_group"):
                dpg.add_text("Nessuna selezione", tag="properties_title")

    def _clear_properties_panel(self):
        children = dpg.get_item_children("properties_group", slot=1)
        if children:
            for child in list(children):
                dpg.delete_item(child)
        dpg.add_text("Nessuna selezione", parent="properties_group", tag="properties_title")

    def _update_properties_panel(self):
        self._clear_properties_panel()
        level = self.levels[self.current_level_idx]
        if self.selected_type is None:
            dpg.add_text("Livello", parent="properties_group")
            dpg.add_input_int(
                label="Width", default_value=int(level.get("width", 1920)),
                callback=self._apply_level_property, user_data="width", parent="properties_group",
            )
            dpg.add_input_int(
                label="Height", default_value=int(level.get("height", 1080)),
                callback=self._apply_level_property, user_data="height", parent="properties_group",
            )
            dpg.add_input_text(
                label="BgType", default_value=level.get("backgroundtype", "parallax"),
                callback=self._apply_level_property, user_data="backgroundtype", parent="properties_group",
            )
            dpg.add_input_text(
                label="BgImage", default_value=level.get("backgroundimage", ""),
                callback=self._apply_level_property, user_data="backgroundimage", parent="properties_group",
            )
            dpg.add_input_text(
                label="BgTexture", default_value=level.get("backgroundtexture", ""),
                callback=self._apply_level_property, user_data="backgroundtexture", parent="properties_group",
            )
            parallax = "\n".join(level.get("parallaximages", []))
            dpg.add_input_text(
                label="Parallax", default_value=parallax, multiline=True,
                callback=self._apply_level_property, user_data="parallaximages", parent="properties_group",
            )
            return

        obj = self._get_selected_obj()
        if obj is None:
            return

        if self.selected_type == "platform":
            dpg.add_text("Piattaforma", parent="properties_group")
            dpg.add_input_float(label="X", default_value=obj["x"], callback=self._apply_property, user_data="x", parent="properties_group")
            dpg.add_input_float(label="Y", default_value=obj["y"], callback=self._apply_property, user_data="y", parent="properties_group")
            dpg.add_input_float(label="Width", default_value=obj["width"], callback=self._apply_property, user_data="width", parent="properties_group")
            dpg.add_input_float(label="Height", default_value=obj["height"], callback=self._apply_property, user_data="height", parent="properties_group")
            color_name = self._color_to_name(obj["color"])
            dpg.add_input_text(label="Color", default_value=color_name, callback=self._apply_property, user_data="color", parent="properties_group")
        elif self.selected_type == "sprite":
            dpg.add_text(f"Sprite: {obj.get('name', '')}", parent="properties_group")
            dpg.add_input_float(label="X", default_value=obj["x"], callback=self._apply_property, user_data="x", parent="properties_group")
            dpg.add_input_float(label="Y", default_value=obj["y"], callback=self._apply_property, user_data="y", parent="properties_group")
            default_w, default_h = self._default_sprite_size(obj.get("name", ""))
            w = obj.get("width") or default_w
            h = obj.get("height") or default_h
            dpg.add_input_float(label="Width", default_value=w, callback=self._apply_property, user_data="width", parent="properties_group")
            dpg.add_input_float(label="Height", default_value=h, callback=self._apply_property, user_data="height", parent="properties_group")
            if obj.get("name", "").upper() == "PORTAL":
                dpg.add_input_text(label="Goto", default_value=obj.get("extra", ""), callback=self._apply_property, user_data="extra", parent="properties_group")

        dpg.add_button(label="Elimina", callback=self._delete_selected, parent="properties_group")


    # ------------------------------------------------------------------
    # Azioni
    # ------------------------------------------------------------------
    def _set_tool(self, tool_name):
        self.tool = tool_name
        self.selected_type = None
        self.selected_index = -1
        dpg.set_value("active_tool_label", self.tool.upper())
        self._update_properties_panel()
        self._set_status(f"Tool attivo: {tool_name}")

    def _reset_view(self):
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.zoom = 1.0

    def _get_selected_obj(self):
        level = self.levels[self.current_level_idx]
        if self.selected_type == "platform":
            platforms = level.get("platforms", [])
            if 0 <= self.selected_index < len(platforms):
                return platforms[self.selected_index]
        elif self.selected_type == "sprite":
            sprites = level.get("sprites", [])
            if 0 <= self.selected_index < len(sprites):
                return sprites[self.selected_index]
        return None

    def _default_sprite_size(self, name):
        name = name.upper()
        if name == "CAPITANO":
            return 100, 100
        if name == "SERGENTE":
            return 100, 100
        if name == "UFO":
            return 96, 96
        if name == "PORTAL":
            return 80, 80
        return 80, 80

    def _color_to_name(self, color):
        if isinstance(color, tuple):
            if len(color) == 4 and color[3] == 0:
                return "TRANSPARENT"
            for name, val in self.platform_colors:
                if isinstance(val, tuple) and len(val) >= 3:
                    if tuple(val[:3]) == tuple(color[:3]):
                        return name
        elif hasattr(color, "r"):
            rgb = (color.r, color.g, color.b)
            for name, val in self.platform_colors:
                if isinstance(val, tuple) and len(val) >= 3:
                    if tuple(val[:3]) == rgb:
                        return name
                elif hasattr(val, "r"):
                    if (val.r, val.g, val.b) == rgb:
                        return name
        for name, val in self.platform_colors:
            if val == color:
                return name
        return "GRAY"

    def _name_to_color(self, name):
        name = name.upper().strip()
        if name == "TRANSPARENT":
            return (0, 0, 0, 0)
        for cname, val in self.platform_colors:
            if cname == name:
                return val
        val = getattr(arcade.color, name, None)
        if val:
            return val
        return arcade.color.GRAY


    # ------------------------------------------------------------------
    # Callback proprieta'
    # ------------------------------------------------------------------
    def _apply_property(self, sender, app_data, user_data):
        obj = self._get_selected_obj()
        if obj is None:
            return
        key = user_data
        try:
            if key in ("x", "y", "width", "height"):
                obj[key] = float(app_data)
            elif key == "color" and self.selected_type == "platform":
                obj["color"] = self._name_to_color(app_data)
            elif key == "extra":
                obj["extra"] = str(app_data)
        except ValueError:
            pass

    def _apply_level_property(self, sender, app_data, user_data):
        level = self.levels[self.current_level_idx]
        key = user_data
        if key in ("width", "height"):
            level[key] = max(100, int(app_data))
        elif key == "parallaximages":
            lines = [line.strip() for line in app_data.splitlines() if line.strip()]
            if lines:
                level["parallaximages"] = lines
            elif "parallaximages" in level:
                del level["parallaximages"]
        else:
            level[key] = str(app_data).strip()
            if not level[key] and key in level:
                del level[key]

    def _delete_selected(self):
        level = self.levels[self.current_level_idx]
        if self.selected_type == "platform":
            platforms = level.get("platforms", [])
            if 0 <= self.selected_index < len(platforms):
                del platforms[self.selected_index]
        elif self.selected_type == "sprite":
            sprites = level.get("sprites", [])
            if 0 <= self.selected_index < len(sprites):
                del sprites[self.selected_index]
        self.selected_type = None
        self.selected_index = -1
        self._update_properties_panel()

    # ------------------------------------------------------------------
    # Livelli
    # ------------------------------------------------------------------
    def _prev_level(self):
        if self.current_level_idx > 0:
            self.current_level_idx -= 1
            self._reset_view()
            self.selected_type = None
            self.selected_index = -1
            self._update_properties_panel()

    def _next_level(self):
        if self.current_level_idx < len(self.levels) - 1:
            self.current_level_idx += 1
            self._reset_view()
            self.selected_type = None
            self.selected_index = -1
            self._update_properties_panel()

    def _show_level_selector(self):
        if dpg.does_item_exist("level_selector_popup"):
            dpg.delete_item("level_selector_popup")
        with dpg.window(
            label="Seleziona livello", modal=True, tag="level_selector_popup",
            width=300, height=120,
        ):
            for i, level in enumerate(self.levels):
                dpg.add_button(
                    label=f"Livello {i + 1}",
                    callback=lambda s, a, u: self._select_level(u),
                    user_data=i,
                )
            dpg.add_separator()
            dpg.add_button(label="Chiudi", callback=lambda: dpg.delete_item("level_selector_popup"))

    def _select_level(self, idx):
        if 0 <= idx < len(self.levels):
            self.current_level_idx = idx
            self._reset_view()
            self.selected_type = None
            self.selected_index = -1
            self._update_properties_panel()
        if dpg.does_item_exist("level_selector_popup"):
            dpg.delete_item("level_selector_popup")

    # ------------------------------------------------------------------
    # File / playtest
    # ------------------------------------------------------------------
    def _save(self):
        try:
            config.save_levels_to_md(config.SETTINGS_MD_PATH, self.levels)
            self._set_status("Salvato!")
        except Exception as e:
            self._set_status(f"Errore salvataggio: {e}")

    def _playtest(self):
        try:
            config.save_levels_to_md(config.SETTINGS_MD_PATH, self.levels)
            game_py = os.path.join(_BASE_DIR, "game.py")
            subprocess.Popen([
                sys.executable, game_py, "--level", str(self.current_level_idx)
            ])
            self._set_status(f"Playtest livello {self.current_level_idx + 1}")
        except Exception as e:
            self._set_status(f"Errore playtest: {e}")

    def _exit(self):
        dpg.stop_dearpygui()

    def _on_key_press(self, sender, app_data, user_data):
        key = app_data
        if key == dpg.mvKey_S and dpg.is_key_down(dpg.mvKey_Control):
            self._save()
        elif key == dpg.mvKey_F5:
            self._playtest()
        elif key == dpg.mvKey_Prior:
            self._prev_level()
        elif key == dpg.mvKey_Next:
            self._next_level()


    # ------------------------------------------------------------------
    # Rendering canvas
    # ------------------------------------------------------------------
    def _clear_canvas(self):
        dpg.delete_item(self.canvas_tag, children_only=True)

    def _draw_rect_world(self, l, b, r, t, color, fill=True, thickness=1.0):
        x1, y1 = self.world_to_screen(l, b)
        x2, y2 = self.world_to_screen(r, t)
        if fill:
            dpg.draw_rectangle((x1, y1), (x2, y2), fill=color, color=(0, 0, 0, 0), thickness=0, parent=self.canvas_tag)
        else:
            dpg.draw_rectangle((x1, y1), (x2, y2), fill=(0, 0, 0, 0), color=color, thickness=thickness, parent=self.canvas_tag)

    def _draw_line_world(self, x1, y1, x2, y2, color, thickness=1.0):
        a = self.world_to_screen(x1, y1)
        b = self.world_to_screen(x2, y2)
        dpg.draw_line(a, b, color=color, thickness=thickness, parent=self.canvas_tag)

    def _draw_text_world(self, text, wx, wy, color, size=14):
        sx, sy = self.world_to_screen(wx, wy)
        dpg.draw_text((sx, sy), text, color=color, size=size, parent=self.canvas_tag)

    def _render_canvas(self):
        level = self.levels[self.current_level_idx]
        level_w = level.get("width", 1920)
        level_h = level.get("height", 1080)

        self._clear_canvas()

        cw, ch = self._canvas_size() or (900, 700)
        dpg.configure_item(self.canvas_tag, width=cw, height=ch)

        dpg.draw_rectangle(
            (0, 0), (cw, ch),
            fill=(30, 30, 30, 255),
            color=(0, 0, 0, 0),
            thickness=0,
            parent=self.canvas_tag,
        )

        grid_color = (60, 60, 60, 255)
        for x in range(0, level_w + 1, 100):
            self._draw_line_world(x, 0, x, level_h, grid_color)
        for y in range(0, level_h + 1, 100):
            self._draw_line_world(0, y, level_w, y, grid_color)

        border_color = (255, 0, 0, 255)
        self._draw_rect_world(0, 0, level_w, level_h, border_color, fill=False, thickness=2.0)

        for i, pf in enumerate(level.get("platforms", [])):
            color = pf.get("color", arcade.color.GRAY)
            rgba = self._arcade_color_to_dpg(color)
            l = pf["x"] - pf["width"] / 2
            r = pf["x"] + pf["width"] / 2
            b = pf["y"] - pf["height"]
            t = pf["y"]
            self._draw_rect_world(l, b, r, t, rgba)
            if self.selected_type == "platform" and self.selected_index == i:
                self._draw_rect_world(l, b, r, t, (255, 255, 0, 255), fill=False, thickness=2.0)

        for i, sp in enumerate(level.get("sprites", [])):
            name = sp.get("name", "").upper()
            x = sp["x"]
            y = sp["y"]
            dw, dh = self._default_sprite_size(name)
            w = sp.get("width") or dw
            h = sp.get("height") or dh
            cy = y + h / 2
            l = x - w / 2
            r = x + w / 2
            b = cy - h / 2
            t = cy + h / 2
            color = self._sprite_color(name)
            self._draw_rect_world(l, b, r, t, color)
            self._draw_text_world(name[:3], l, t + 5, (255, 255, 255, 255), size=12)
            if self.selected_type == "sprite" and self.selected_index == i:
                self._draw_rect_world(l, b, r, t, (255, 255, 0, 255), fill=False, thickness=2.0)

        info = f"Liv {self.current_level_idx + 1}/{len(self.levels)} | Pan {int(self.pan_x)},{int(self.pan_y)} | Zoom {self.zoom:.2f}"
        dpg.draw_text((10, 10), info, color=(255, 255, 0, 255), size=14, parent=self.canvas_tag)

    def _arcade_color_to_dpg(self, color):
        if isinstance(color, tuple):
            if len(color) == 4:
                return list(color)
            return list(color) + [255]
        if hasattr(color, "r"):
            return [color.r, color.g, color.b, 255]
        return [128, 128, 128, 255]

    def _sprite_color(self, name):
        name = name.upper()
        colors = {
            "CAPITANO": (0, 200, 255, 200),
            "SERGENTE": (255, 80, 80, 200),
            "UFO": (200, 80, 255, 200),
            "PORTAL": (0, 255, 150, 200),
        }
        return list(colors.get(name, (200, 200, 200, 200)))


    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------
    def _handle_input(self):
        if not dpg.is_item_hovered(self.canvas_window_tag):
            return

        mx, my = dpg.get_mouse_pos(local=False)
        wx_win, wy_win = self._canvas_pos()
        sx = mx - wx_win
        sy = my - wy_win
        cw, ch = self._canvas_size()
        if sx < 0 or sx > cw or sy < 0 or sy > ch:
            return

        wheel = dpg.get_mouse_wheel()
        if wheel != 0:
            old_world = self.screen_to_world(sx, sy)
            if wheel > 0:
                self.zoom = min(self.zoom * 1.2, 10.0)
            else:
                self.zoom = max(self.zoom / 1.2, 0.1)
            new_world = self.screen_to_world(sx, sy)
            self.pan_x += old_world[0] - new_world[0]
            self.pan_y += old_world[1] - new_world[1]

        if dpg.is_mouse_button_dragging(dpg.mvMouseButton_Middle) or (
            self.tool == "select" and dpg.is_mouse_button_dragging(dpg.mvMouseButton_Left)
        ):
            dx, dy = dpg.get_mouse_drag_delta()
            self.pan_x -= dx / self.zoom
            self.pan_y += dy / self.zoom
            dpg.reset_mouse_drag_delta()

        if dpg.is_mouse_button_clicked(dpg.mvMouseButton_Left):
            world_x, world_y = self.screen_to_world(sx, sy)
            if self.tool == "select":
                self._try_select(world_x, world_y)
            else:
                self._try_insert(world_x, world_y)

        if self.tool == "select" and self.selected_type and dpg.is_mouse_button_dragging(dpg.mvMouseButton_Left):
            dx, dy = dpg.get_mouse_drag_delta()
            if not self.dragging:
                self.dragging = True
            obj = self._get_selected_obj()
            if obj:
                obj["x"] += dx / self.zoom
                obj["y"] -= dy / self.zoom
                self._update_properties_panel()
            dpg.reset_mouse_drag_delta()
        elif not dpg.is_mouse_button_down(dpg.mvMouseButton_Left):
            self.dragging = False

    def _try_select(self, wx, wy):
        level = self.levels[self.current_level_idx]
        sprites = level.get("sprites", [])
        best_idx = -1
        best_type = None
        best_dist = float("inf")

        for i, sp in enumerate(reversed(sprites)):
            real_i = len(sprites) - 1 - i
            name = sp.get("name", "").upper()
            dw, dh = self._default_sprite_size(name)
            w = sp.get("width") or dw
            h = sp.get("height") or dh
            cy = sp["y"] + h / 2
            half_w = w / 2
            half_h = h / 2
            if (sp["x"] - half_w <= wx <= sp["x"] + half_w and
                    cy - half_h <= wy <= cy + half_h):
                dist = abs(wx - sp["x"]) + abs(wy - cy)
                if dist < best_dist:
                    best_dist = dist
                    best_idx = real_i
                    best_type = "sprite"

        for i, pf in enumerate(reversed(level.get("platforms", []))):
            real_i = len(level.get("platforms", [])) - 1 - i
            l = pf["x"] - pf["width"] / 2
            r = pf["x"] + pf["width"] / 2
            b = pf["y"] - pf["height"]
            t = pf["y"]
            if l <= wx <= r and b <= wy <= t:
                dist = abs(wx - pf["x"]) + abs(wy - (t - pf["height"] / 2))
                if dist < best_dist:
                    best_dist = dist
                    best_idx = real_i
                    best_type = "platform"

        self.selected_type = best_type
        self.selected_index = best_idx
        self._update_properties_panel()

    def _try_insert(self, wx, wy):
        level = self.levels[self.current_level_idx]
        if self.tool == "platform":
            level.setdefault("platforms", []).append({
                "x": wx,
                "y": wy,
                "width": 200.0,
                "height": 20.0,
                "color": arcade.color.GRAY,
            })
            self.selected_type = "platform"
            self.selected_index = len(level["platforms"]) - 1
            self.tool = "select"
            dpg.set_value("active_tool_label", self.tool.upper())
            self._set_status("Piattaforma inserita")
        elif self.tool in ("capitano", "sergente", "ufo", "portal"):
            name = self.tool.upper()
            sprites = level.setdefault("sprites", [])
            if name == "CAPITANO":
                sprites = [sp for sp in sprites if sp.get("name", "").upper() != "CAPITANO"]
                level["sprites"] = sprites
            new_sprite = {"name": name, "x": wx, "y": wy}
            if name == "PORTAL":
                new_sprite["extra"] = "2"
            sprites.append(new_sprite)
            self.selected_type = "sprite"
            self.selected_index = len(sprites) - 1
            self.tool = "select"
            dpg.set_value("active_tool_label", self.tool.upper())
            self._set_status(f"{name} inserito")
        self._update_properties_panel()

    def _set_status(self, msg):
        self.status_msg = msg
        if dpg.does_item_exist(self.status_tag):
            dpg.set_value(self.status_tag, msg)

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self):
        while dpg.is_dearpygui_running():
            self._handle_input()
            self._render_canvas()
            dpg.render_dearpygui_frame()
        dpg.destroy_context()


def main():
    editor = LevelEditor()
    editor.run()


if __name__ == "__main__":
    main()

