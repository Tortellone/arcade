"""Meteorite che cade a intervalli regolari dal punto in cui e' posizionato."""

import random

import arcade

from . import config

METEORITE_FPS = 15.0


def load_meteorite_textures():
    """Lo sprite sheet e' una griglia 4x5 con l'ultima cella vuota."""
    path = config._resolve_sprite_path(config.SPRITE_FOLDER, "sprite_meteorite")
    return config.load_sprite_sheet(path, rows=4, cols=5)[:19]


class Meteorite(arcade.Sprite):
    """Cade, esplode sulle piattaforme e ricompare dopo `interval` secondi.

    Se lo distrugge il Capitano non ricompare fino al riavvio del livello.
    """

    config_key = "meteorite"
    explosion_scale = 1.2

    def __init__(self, center_x: float, center_y: float):
        textures = load_meteorite_textures()
        super().__init__(textures[0], center_x=center_x, center_y=center_y)
        self.textures = textures
        self.width, self.height = config.get_sprite_size(self.config_key)
        self.start_y = center_y
        self.speed = config.get_setting(self.config_key, "speed", 6.0)
        self.interval = config.get_setting(self.config_key, "interval", 3.0)
        self.time_counter = 0.0
        self.falling = False
        self.visible = False
        # Attesa iniziale casuale: piu' meteoriti non cadono tutti insieme
        self.wait_timer = random.uniform(0.0, self.interval)

    def can_be_hit(self):
        return self.falling

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        if not self.falling:
            self.wait_timer -= delta_time
            if self.wait_timer <= 0:
                self.falling = True
                self.visible = True
            return
        self.time_counter += delta_time
        self.texture = self.textures[int(self.time_counter * METEORITE_FPS) % len(self.textures)]
        self.center_y -= self.speed * delta_time * 60

    def hits_platform(self, platforms):
        """Confronta il corpo del meteorite (senza gli angoli vuoti) con le piattaforme."""
        half_w, half_h = self.width * 0.35, self.height * 0.45
        return any(
            self.center_x + half_w > left and self.center_x - half_w < right
            and self.center_y + half_h > bottom and self.center_y - half_h < top
            for left, bottom, right, top in (p.bounds for p in platforms)
        )

    def reset(self):
        """Torna in attesa nel punto di partenza."""
        self.falling = False
        self.visible = False
        self.center_y = self.start_y
        self.wait_timer = self.interval

    def die(self):
        self.remove_from_sprite_lists()
