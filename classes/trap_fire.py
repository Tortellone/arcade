"""Trappola di fuoco: si accende quando il Capitano ne raggiunge il centro."""

import arcade

from . import config


def load_trap_fire_textures():
    return config.load_sprite_sheet(config._resolve_sprite_path(config.SPRITE_FOLDER, "trap_fire"))


class TrapFire(arcade.Sprite):
    """Griglia a terra che, attivata, ripete l'animazione `cycles` volte e poi si riarma.

    Finche' la fiamma e' alta uccide chiunque sia sulla trappola, nemici compresi.
    """

    config_key = "trapfire"
    BURNING_FRAMES = range(2, 9)  # prima ci sono solo scintille, alla fine solo fumo
    CENTER_TOLERANCE = 5.0        # distanza dal centro che basta ad attivarla

    def __init__(self, center_x: float, center_y: float):
        textures = load_trap_fire_textures()
        super().__init__(textures[0], center_x=center_x, center_y=center_y)
        self.textures = textures
        self.width, self.height = config.get_sprite_size(self.config_key)
        self.cycles = max(1, int(config.get_setting(self.config_key, "cycles", 3)))
        self.fps = max(1.0, config.get_setting(self.config_key, "fps", 15.0))
        self.upside_down = False  # True: griglia in alto e fiamma verso il basso
        self.active = False
        self.time_counter = 0.0
        # Altezza della fiamma in ogni fotogramma, come frazione dello sprite
        boxes = [t.image.getchannel("A").getbbox() for t in textures]
        self._flame_heights = [1 - box[1] / t.height if box else 0.0 for box, t in zip(boxes, textures)]

    def _frame(self):
        return int(self.time_counter * self.fps)

    @property
    def bounds(self):
        """Rettangolo (left, bottom, right, top) dell'intero sprite.

        self.top e self.bottom seguono invece l'area di collisione, cioe' la sola griglia.
        """
        half_w, half_h = abs(self.width) / 2, self.height / 2
        return self.center_x - half_w, self.center_y - half_h, self.center_x + half_w, self.center_y + half_h

    def _is_on(self, sprite):
        """True se il personaggio poggia sulla trappola o ci salta sopra (sotto, se e' capovolta)."""
        _, bottom, _, top = self.bounds
        half = sprite.height / 2
        if self.upside_down:
            return bottom < sprite.center_y + half <= top + 5.0
        return bottom - 5.0 <= sprite.center_y - half < top

    def try_activate(self, player, prev_x):
        """Si accende se il Capitano e' al centro o lo ha superato in questo frame."""
        if self.active or player.is_dead or not self._is_on(player):
            return
        before, now = prev_x - self.center_x, player.center_x - self.center_x
        if abs(now) <= self.CENTER_TOLERANCE or before * now < 0:
            self.active = True
            self.time_counter = 0.0

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        if not self.active:
            return
        self.time_counter += delta_time
        if self._frame() >= self.cycles * len(self.textures):
            self.active = False
            self.texture = self.textures[0]
        else:
            self.texture = self.textures[self._frame() % len(self.textures)]

    @property
    def flame_bounds(self):
        """Rettangolo (left, bottom, right, top) in cui la fiamma uccide, o None."""
        frame = self._frame() % len(self.textures)
        if not self.active or frame not in self.BURNING_FRAMES:
            return None
        left, bottom, right, top = self.bounds
        height = self.height * self._flame_heights[frame]
        if self.upside_down:
            return left, top - height, right, top
        return left, bottom, right, bottom + height

    def burns(self, sprite):
        """True se la fiamma raggiunge un personaggio il cui centro e' sulla trappola."""
        bounds = self.flame_bounds
        if bounds is None:
            return False
        left, bottom, right, top = bounds
        half = sprite.height / 2
        return left <= sprite.center_x <= right and sprite.center_y - half < top and sprite.center_y + half > bottom
