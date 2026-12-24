"""Oggetto generico: un'immagine, fissa o animata, che reagisce agli eventi con un'azione."""

import arcade
from PIL import Image

from . import config

# Texture delle zone senza immagine: non si vede, ma occupa tutto il rettangolo
_ZONE_SIZE = 100
_ZONE_TEXTURE = arcade.Texture(
    Image.new("RGBA", (_ZONE_SIZE, _ZONE_SIZE)),
    hit_box_points=((-50.0, -50.0), (50.0, -50.0), (50.0, 50.0), (-50.0, 50.0)),
)


class Oggetto(arcade.Sprite):
    """`events` associa gli eventi di config.EVENTS a (azione, valore): le azioni le esegue GameView.

    Senza immagine e' una zona invisibile, che reagisce agli stessi eventi.
    Con `animate_on_event` sta fermo sul primo fotogramma finche' non succede un evento: allora
    si anima una volta, resta sull'ultimo e solo a quel punto l'azione viene eseguita.
    """

    def __init__(self, center_x, center_y, image, events, animate_on_event=False):
        frames = config.load_object_frames(image)
        self.is_zone = not frames
        super().__init__(frames[0] if frames else _ZONE_TEXTURE, center_x=center_x, center_y=center_y)
        if frames:
            self.textures = frames
        else:
            self.width, self.height = config.get_sprite_size("oggetto")
            self.visible = False
        self.events = events
        self.fps = max(1.0, config.get_setting("oggetto", "fps", 12.0))
        self.time_counter = 0.0
        self.animate_on_event = animate_on_event and len(frames) > 1
        self.pending = None  # evento in attesa della fine dell'animazione

    @property
    def animation_done(self):
        return not self.animate_on_event or self.time_counter * self.fps >= len(self.textures)

    def wait_animation(self, event, scored):
        """True se l'azione deve aspettare l'animazione, che parte con il primo evento."""
        if self.animation_done:
            return False
        if self.pending is None:
            self.pending = (event, scored)
        return True

    def take_ready_event(self):
        """Evento (nome, scored) la cui animazione e' finita, una volta sola, o None."""
        if self.pending is None or not self.animation_done:
            return None
        ready, self.pending = self.pending, None
        return ready

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        if self.animate_on_event:
            if self.pending:
                self.time_counter += delta_time
                self.texture = self.textures[min(int(self.time_counter * self.fps), len(self.textures) - 1)]
        elif len(self.textures) > 1:
            self.time_counter += delta_time
            self.texture = self.textures[int(self.time_counter * self.fps) % len(self.textures)]
