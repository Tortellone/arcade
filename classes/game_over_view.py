"""Schermata di fine partita, vinta o persa, con riepilogo del punteggio."""

import arcade
from arcade.camera.default import ViewportProjector

from . import config

# Etichette mostrate nel riepilogo, nell'ordine di visualizzazione
SCORE_LABELS = (
    ("ufo", "UFO"),
    ("sergente", "Sergenti"),
    ("sniper", "Sniper"),
    ("maresciallo", "Marescialli"),
    ("carroarmato", "Carri armati"),
    ("meteorite", "Meteoriti"),
    ("anello", "Anelli"),
    ("bonus", "Bonus"),  # punti dati dalle logiche: solo se ce ne sono stati
)


class GameOverView(arcade.View):
    """Riepiloga la partita appena conclusa e permette di ricominciare."""

    INPUT_DELAY = 0.6  # evita di ripartire per un tasto ancora premuto

    def __init__(self, game_view, won=False):
        super().__init__()
        self.game_view = game_view
        self.won = won
        self._elapsed = 0.0
        self._joy_was_pressed = True
        self._texts = []

    def on_show_view(self):
        self._build_texts()

    def on_resize(self, width, height):
        super().on_resize(width, height)
        self._build_texts()

    def _build_texts(self):
        cx = self.window.width / 2
        y = self.window.height / 2 + 260
        self._texts = [
            arcade.Text("HAI VINTO!" if self.won else "GAME OVER", cx, y,
                        arcade.color.GREEN if self.won else arcade.color.RED, 64, anchor_x="center", bold=True)
        ]
        y -= 90
        for key, label in SCORE_LABELS:
            if key == "bonus" and key not in self.game_view.stats:
                continue
            count, points = self.game_view.stats.get(key, (0, 0))
            self._texts += [
                arcade.Text(label, cx - 260, y, arcade.color.WHITE, 22),
                arcade.Text(f"x {count}", cx + 60, y, arcade.color.LIGHT_GRAY, 22, anchor_x="right"),
                arcade.Text(str(points), cx + 260, y, arcade.color.WHITE, 22, anchor_x="right"),
            ]
            y -= 40
        y -= 25
        self._texts += [
            arcade.Text("PUNTEGGIO", cx - 260, y, arcade.color.YELLOW, 30, bold=True),
            arcade.Text(str(self.game_view.score), cx + 260, y, arcade.color.YELLOW, 30, anchor_x="right", bold=True),
            arcade.Text(
                "INVIO o pulsante A: ricomincia     ESC: esci", cx, y - 90,
                arcade.color.WHITE, 18, anchor_x="center",
            ),
        ]

    def on_draw(self):
        self.clear(color=(15, 15, 25, 255))
        with ViewportProjector(context=self.window.ctx).activate():
            for text in self._texts:
                text.draw()

    def on_update(self, delta_time: float):
        self._elapsed += delta_time
        pressed = self.game_view.xinput.is_button_pressed(button_mask=config.XINPUT_GAMEPAD_A)
        if pressed and not self._joy_was_pressed:
            self._restart()
        self._joy_was_pressed = pressed

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            self.window.close()
        elif key in (arcade.key.ENTER, arcade.key.NUM_ENTER):
            self._restart()

    def _restart(self):
        if self._elapsed < self.INPUT_DELAY:
            return
        self.game_view.new_game()
        self.window.show_view(self.game_view)
