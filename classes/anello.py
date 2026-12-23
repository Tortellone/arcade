"""Anello da raccogliere per ottenere punti."""

import arcade

from . import config

ANELLO_FPS = 12.0


class Anello(arcade.Sprite):
    """Oggetto animato che assegna punti al contatto con il Capitano."""

    config_key = "anello"

    def __init__(self, center_x: float, center_y: float):
        path = config._resolve_sprite_path(config.SPRITE_FOLDER, "sprite_ring")
        textures = config.load_sprite_sheet(path)
        super().__init__(textures[0], center_x=center_x, center_y=center_y)
        self.textures = textures
        self.width, self.height = config.get_sprite_size(self.config_key)
        self.time_counter = 0.0

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        self.time_counter += delta_time
        self.texture = self.textures[int(self.time_counter * ANELLO_FPS) % len(self.textures)]
