"""Oggetto generico: un'immagine, fissa o animata, comandata da una logica."""

import arcade
from arcade.hitbox import RotatableHitBox
from PIL import Image

from . import config
from .elemento import Elemento

# Texture delle zone senza immagine: non si vede, ma occupa tutto il rettangolo
_ZONE_SIZE = 100
_ZONE_TEXTURE = arcade.Texture(
    Image.new("RGBA", (_ZONE_SIZE, _ZONE_SIZE)),
    hit_box_points=((-50.0, -50.0), (50.0, -50.0), (50.0, 50.0), (-50.0, 50.0)),
)


class _Animation:
    """Animazione avviata da un nodo sprite: `cycles` ripetizioni, poi resta come dice `end`.

    Con `reverse` i fotogrammi scorrono al contrario: il primo mostrato e' l'ultimo dell'immagine.
    """

    def __init__(self, cycles, fps, end, reverse=False):
        self.cycles, self.fps, self.end, self.reverse = cycles, fps, end, reverse
        self.time = 0.0

    def frame(self, count):
        """Fotogramma attuale, su `count`."""
        if self.end != "loop" and self.done(count):
            frame = 0 if self.end == "first" else count - 1
        else:
            frame = int(self.time * self.fps) % count
        return count - 1 - frame if self.reverse else frame

    def done(self, count):
        return self.time * self.fps >= self.cycles * count


class Oggetto(Elemento, arcade.Sprite):
    """Senza immagine e' una zona invisibile, che reagisce agli stessi eventi.

    Finche' la logica non avvia un'animazione si ripete quella dell'immagine o, con `still`,
    resta sul primo fotogramma.
    """

    flips = (False, False)  # riflessi del livello, da applicare anche a un'immagine nuova

    def __init__(self, center_x, center_y, image, still=False):
        frames = config.load_object_frames(image)
        self.is_zone = not frames
        super().__init__(frames[0] if frames else _ZONE_TEXTURE, center_x=center_x, center_y=center_y)
        if frames:
            self.textures = frames
        else:
            self.width, self.height = config.get_sprite_size("oggetto")
            self.visible = False
        self.fps = max(1.0, config.get_setting("oggetto", "fps", 12.0))
        self.time_counter = 0.0
        self.still = still
        self._animation = None

    def set_image(self, image):
        """Cambia immagine mantenendo le dimensioni. False se il file non c'e'."""
        frames = config.load_object_frames(image)
        if not frames:
            return False
        if any(self.flips):
            frames = config.flip_frames(frames, *self.flips)
        size = self.width, self.height
        self.is_zone = False
        self.textures = frames
        self.texture = frames[0]
        self.width, self.height = size
        self.hit_box = RotatableHitBox(frames[0].hit_box_points, position=self.position, scale=self.scale)
        self._animation = None
        self.time_counter = 0.0
        self.visible = not self.hidden
        return True

    def play_animation(self, cycles, fps, end, reverse=False):
        """Riparte dal primo fotogramma (con `reverse` dall'ultimo), sostituendo l'animazione in corso. None se non e' animato."""
        if len(self.textures) < 2:
            return None
        self._animation = _Animation(cycles, fps or self.fps, end, reverse)
        self.texture = self.textures[self._animation.frame(len(self.textures))]
        return self._animation

    def animation_running(self, animation):
        return not self.destroyed and animation is self._animation and not animation.done(len(self.textures))

    def set_hidden(self, hidden):
        self.hidden = hidden
        self.visible = not hidden and not self.is_zone

    def destroy(self):
        self.destroyed = True
        self.remove_from_sprite_lists()

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        if self._movement:
            dx, dy = self.movement_step(delta_time)
            self.position = self.center_x + dx, self.center_y + dy
        if self._animation:
            self._animation.time += delta_time
            self.texture = self.textures[self._animation.frame(len(self.textures))]
        elif not self.still and len(self.textures) > 1:
            self.time_counter += delta_time
            self.texture = self.textures[int(self.time_counter * self.fps) % len(self.textures)]
