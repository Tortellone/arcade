"""Schermata iniziale dell'editor: scelta e creazione dei progetti."""

import glob
import os
import time

import arcade
import arcade.gui

from . import config, progetti
from . import editor_ui as ui

ROW_H, ROW_GAP = 60, 8
CARD_W = 560


class ProjectView(arcade.View):
    """Elenco dei progetti. `back` e' l'editor a cui tornare con Esc, se si sta cambiando progetto."""

    def __init__(self, back=None):
        super().__init__()
        self.back = back
        self.selected = 0
        self.scroll = 0
        self.message = ""
        self.mouse = (-1, -1)
        self.rects = []        # aree cliccabili del frame: (x1, y1, x2, y2, funzione)
        self.name_field = None  # campo del nome mentre si crea un progetto
        self._focus_pending = False
        self._last_click = (None, 0.0)
        self.ui_manager = arcade.gui.UIManager()
        self._read_projects(config.PROJECT_NAME or progetti.last_project())

    def _read_projects(self, select):
        """Rilegge la cartella e seleziona il progetto indicato."""
        self.names = progetti.list_projects()
        self.selected = self.names.index(select) if select in self.names else 0
        self.thumbnails = {name: self._thumbnail(name) for name in self.names}

    @staticmethod
    def _thumbnail(name):
        """Primo fotogramma del protagonista, per riconoscere il progetto."""
        pattern = os.path.join(glob.escape(config.PROJECTS_FOLDER), glob.escape(name),
                               "sprites", "sprite_capitano_idle_*x*.png")
        path = next((p for p in sorted(glob.glob(pattern)) if "_shot_" not in p), None)
        return ui.first_frame(path, os.path.getmtime(path)) if path else None

    # --- Azioni ---

    def open_selected(self):
        if self.names:
            self._open(self.names[self.selected])

    def _open(self, name):
        from .editor_view import EditorView  # i due moduli si richiamano a vicenda

        try:
            config.open_project(name)
        except (OSError, ValueError) as e:
            self.message = f"{name}: {e}"
            return
        progetti.remember(name)
        self.window.set_caption(f"Capitano Level Editor - {name}")
        self.window.show_view(EditorView())

    def leave(self):
        """Torna all'editor o, all'avvio, lo chiude."""
        if self.back:
            self.window.show_view(self.back)
        else:
            self.window.close()

    def new_project(self):
        """Mostra il campo per il nome del nuovo progetto."""
        if not self.names:
            self.message = "Serve almeno un progetto da copiare"
            return
        self.message = ""
        self.name_field = arcade.gui.UIInputText(
            width=CARD_W - 48, height=30, font_name=ui.FONT, font_size=12, text_color=ui.TEXT,
            caret_color=ui.TEXT, border_color=ui.BORDER, border_width=1,
        )
        self.name_field.with_background(color=ui.CANVAS).with_padding(left=7, right=7, top=4)
        self.ui_manager.add(self.name_field)
        self._place_field()
        self.ui_manager.enable()
        self._focus_pending = True

    def cancel_new(self):
        self.name_field = None
        self.message = ""
        self.ui_manager.clear()
        self.ui_manager.disable()

    def create(self):
        name = self.name_field.text.strip()
        try:
            progetti.create_project(name, self.names[self.selected])
        except (OSError, ValueError) as e:
            self.message = str(e)
            return
        self.cancel_new()
        self._read_projects(name)
        self._open(name)

    # --- Disegno ---

    def _card(self):
        """(sinistra, basso, larghezza, altezza, righe visibili) del riquadro centrale."""
        w, h = self.window.width, self.window.height
        if self.name_field:
            height, shown = 214, 0
        else:
            shown = max(1, min(len(self.names), int((h - 40 - 170) // (ROW_H + ROW_GAP))))
            height = 170 + shown * (ROW_H + ROW_GAP)
        return int((w - CARD_W) / 2), int((h - height) / 2), CARD_W, height, shown

    def _place_field(self):
        left, bottom, width, height, _ = self._card()
        self.name_field.rect = arcade.LBWH(left + 24, bottom + height - 118, width - 48, 30)

    def _button(self, x, y, w, label, action, primary=False, enabled=True):
        hover = enabled and x <= self.mouse[0] <= x + w and y <= self.mouse[1] <= y + 32
        if primary and enabled:
            fill, border = ui.ACCENT, ui.ACCENT
        else:
            fill, border = ui.HOVER if hover else ui.RAISED, ui.BORDER
        ui.draw_box(x, y, w, 32, fill, border)
        color = ui.DISABLED if not enabled else ui.WHITE if primary else ui.TEXT
        ui.draw_label(label, x + w / 2, y + 17, color, 11, anchor_x="center")
        if enabled:
            self.rects.append((x, y, x + w, y + 32, action))

    def on_draw(self):
        self.clear(color=ui.CANVAS)
        self.rects = []
        left, bottom, width, height, shown = self._card()
        top = bottom + height
        ui.draw_box(left, bottom, width, height, ui.SURFACE, ui.BORDER, radius=10)
        right = left + width - 24
        if self.name_field:
            ui.draw_label("Nuovo progetto", left + 24, top - 30, size=15, bold=True)
            ui.draw_label(f"Nome (parte come copia di: {self.names[self.selected]})", left + 24, top - 66, ui.MUTED, 10)
            self._place_field()
            self.ui_manager.draw()
            self._button(right - 100, bottom + 20, 100, "Crea", self.create, primary=True)
            self._button(right - 208, bottom + 20, 100, "Annulla", self.cancel_new)
        else:
            self._draw_list(left, top, width, shown)
            has_projects = bool(self.names)
            self._button(left + 24, bottom + 20, 140, "Nuovo progetto", self.new_project, enabled=has_projects)
            self._button(right - 100, bottom + 20, 100, "Apri", self.open_selected, primary=True, enabled=has_projects)
            self._button(right - 208, bottom + 20, 100, "Annulla" if self.back else "Esci", self.leave)
        if self.message:
            text = self.message if len(self.message) <= 88 else self.message[:86] + "..."
            ui.draw_label(text, left + 24, bottom + 68, (255, 128, 128, 255), 10)

    def _draw_list(self, left, top, width, shown):
        ui.draw_label("Scegli il progetto", left + 24, top - 30, size=15, bold=True)
        self.scroll = max(0, min(self.scroll, len(self.names) - shown))
        if not self.names:
            ui.draw_label("Nessun progetto nella cartella progetti", left + 24, top - 88, ui.MUTED, 11)
        elif len(self.names) > shown:
            ui.draw_label(f"{self.scroll + 1}-{self.scroll + shown} di {len(self.names)}", left + width - 24, top - 30,
                          ui.MUTED, 9, anchor_x="right")
        x, row_w = left + 24, width - 48
        for row, index in enumerate(range(self.scroll, min(self.scroll + shown, len(self.names)))):
            name = self.names[index]
            y = top - 60 - ROW_H - row * (ROW_H + ROW_GAP)
            hover = x <= self.mouse[0] <= x + row_w and y <= self.mouse[1] <= y + ROW_H
            chosen = index == self.selected
            fill = ui.ACCENT_DARK if chosen else ui.HOVER if hover else ui.RAISED
            ui.draw_box(x, y, row_w, ROW_H, fill, ui.ACCENT if chosen else ui.BORDER, radius=6)
            texture = self.thumbnails.get(name)
            if texture:
                arcade.draw_texture_rect(texture, arcade.XYWH(x + 36, y + ROW_H / 2, texture.width, texture.height))
            label = name if len(name) <= 44 else name[:42] + "..."
            ui.draw_label(label, x + 72, y + ROW_H / 2, ui.TEXT, 13, bold=True)
            if self.back and name == config.PROJECT_NAME:
                ui.draw_label("aperto", x + row_w - 14, y + ROW_H / 2, ui.MUTED, 9, anchor_x="right")
            self.rects.append((x, y, x + row_w, y + ROW_H, lambda index=index: self._click_row(index)))

    # --- Input ---

    def _click_row(self, index):
        now = time.time()
        previous, clicked = self._last_click
        self._last_click = (index, now)
        self.selected = index
        self.message = ""
        if previous == index and now - clicked < 0.35:
            self.open_selected()

    def _move(self, step):
        if self.names:
            self.selected = max(0, min(self.selected + step, len(self.names) - 1))
            self.message = ""
            shown = self._card()[4]
            self.scroll = max(self.selected - shown + 1, min(self.scroll, self.selected))

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse = (x, y)

    def on_mouse_press(self, x, y, button, modifiers):
        self.mouse = (x, y)
        if button == arcade.MOUSE_BUTTON_LEFT:
            action = next((r[4] for r in self.rects if r[0] <= x <= r[2] and r[1] <= y <= r[3]), None)
            if action:
                action()

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if scroll_y:
            self.scroll -= 1 if scroll_y > 0 else -1

    def on_key_press(self, key, modifiers):
        enter = key in (arcade.key.ENTER, arcade.key.NUM_ENTER)
        if self.name_field:
            if key == arcade.key.ESCAPE:
                self.cancel_new()
            elif enter:
                self.create()
        elif key == arcade.key.ESCAPE:
            self.leave()
        elif enter:
            self.open_selected()
        elif key in (arcade.key.UP, arcade.key.DOWN):
            self._move(-1 if key == arcade.key.UP else 1)
        elif key == arcade.key.N and modifiers & arcade.key.MOD_CTRL:
            self.new_project()

    def on_show_view(self):
        # Arrivando dall'editor il cursore puo' essere quello di uno strumento
        self.window.set_mouse_cursor(self.window.get_system_mouse_cursor(self.window.CURSOR_DEFAULT))

    def on_update(self, delta_time):
        if self._focus_pending and self.name_field:
            self._focus_pending = False
            self.name_field.activate()
