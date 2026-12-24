"""Parti comuni alle schermate aperte dall'editor: mappa dei livelli e logiche."""

import math

import arcade

from . import editor_ui as ui

TOP_H, STATUS_H = 52, 28


class EditorPage(arcade.View):
    """Schermata a tutta finestra sopra `editor`, di cui usa cronologia, messaggi e finestre di dialogo."""

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.mouse = (-1, -1)
        self.rects = []  # aree cliccabili del frame: (x1, y1, x2, y2, funzione)

    # --- Disegno ---

    def _hovering(self, x1, y1, x2, y2):
        return not self.editor.dialog_open and x1 <= self.mouse[0] <= x2 and y1 <= self.mouse[1] <= y2

    def _draw_button(self, x, y, w, h, label, action, enabled=True, fill=ui.RAISED):
        """Pulsante con l'angolo in basso a sinistra in (x, y). Restituisce True se il mouse e' sopra."""
        hover = enabled and self._hovering(x, y, x + w, y + h)
        if hover and fill == ui.RAISED:
            fill = ui.HOVER
        ui.draw_box(x, y, w, h, fill if enabled else ui.SURFACE, ui.BORDER)
        ui.draw_label(label, x + w / 2, y + h / 2 + 1, ui.TEXT if enabled else ui.DISABLED, 10, anchor_x="center")
        if enabled:
            self.rects.append((x, y, x + w, y + h, action))
        return hover

    def _draw_header(self, title, buttons):
        """Barra in alto con titolo e pulsanti (testo, larghezza, funzione, attivo, colore), da destra.

        Restituisce la x della fine del titolo.
        """
        w, h = self.window.width, self.window.height
        arcade.draw_lrbt_rectangle_filled(0, w, h - TOP_H, h, ui.SURFACE)
        arcade.draw_line(0, h - TOP_H, w, h - TOP_H, ui.BORDER, 1)
        x = w - 12
        for label, width, action, enabled, fill in buttons:
            x -= width
            self._draw_button(x, h - TOP_H / 2 - 15, width, 30, label, action, enabled, fill)
            x -= 7
        return 16 + ui.draw_label(title, 16, h - TOP_H / 2, size=14, bold=True)

    def _draw_footer(self, text, help_text="", color=ui.TEXT):
        """Barra in basso; le istruzioni a destra compaiono solo se c'e' spazio."""
        w = self.window.width
        arcade.draw_lrbt_rectangle_filled(0, w, 0, STATUS_H, ui.SURFACE)
        arcade.draw_line(0, STATUS_H, w, STATUS_H, ui.BORDER, 1)
        room = int((w - 24) / 6.6)
        if len(text) + len(help_text) + 6 <= room:
            ui.draw_label(help_text, w - 12, STATUS_H / 2 + 1, ui.MUTED, 9, anchor_x="right")
        ui.draw_label(text if len(text) <= room else text[:room - 3] + "...", 12, STATUS_H / 2 + 1, color, 9)

    def _draw_toast(self):
        editor = self.editor
        if editor.status_timer <= 0 or not editor.status_msg:
            return
        width = min(self.window.width - 20, 40 + math.ceil(len(editor.status_msg) / 4) * 28)
        x = (self.window.width - width) / 2
        fill, border = (ui.DANGER_DARK, ui.DANGER) if editor.status_error else (ui.RAISED, ui.ACCENT)
        ui.draw_box(x, STATUS_H + 16, width, 34, fill, border, radius=8)
        ui.draw_label(editor.status_msg, x + width / 2, STATUS_H + 34, size=11, anchor_x="center")

    # --- Input ---

    def _click_button(self, x, y):
        """Esegue l'azione del pulsante sotto il mouse. Restituisce False se non ce n'e' uno."""
        action = next((r[4] for r in reversed(self.rects) if r[0] <= x <= r[2] and r[1] <= y <= r[3]), None)
        if action is None:
            return False
        action()
        return True

    def on_update(self, delta_time):
        # Qui l'editor non riceve aggiornamenti: i suoi messaggi compaiono in questa schermata
        self.editor.update_dialog(delta_time)

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse = self.editor.mouse = (x, y)

    def on_mouse_leave(self, x, y):
        self.mouse = self.editor.mouse = (-1, -1)

    def on_close(self):
        # La conferma per le modifiche non salvate e' dell'editor
        if self.editor.is_dirty:
            self.window.show_view(self.editor)
            return self.editor.on_close()
        return None

    def on_show_view(self):
        # L'editor puo' aver lasciato il cursore di uno strumento
        self.window.set_mouse_cursor(self.window.get_system_mouse_cursor(self.window.CURSOR_DEFAULT))
