"""Piattaforma colorata/texture per il level design."""

import arcade

from . import config
from .elemento import Elemento


class Piattaforma(Elemento, arcade.Sprite):
    """Sprite rettangolare usato come superficie di appoggio.

    Il parametro `y` rappresenta la superficie superiore (dove si cammina).
    Lo sprite viene centrato in modo che il suo bordo superiore corrisponda a y.

    Se viene passato un percorso texture, la piattaforma viene disegnata con
    quella texture ripetuta (tiling) al posto del colore pieno.

    Con `solid` False e' una decorazione: si disegna soltanto. Con
    `destructible` True il Capitano la distrugge dopo `hits` colpi.
    """

    is_lift = False
    element = "platform"

    def __init__(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        color,
        texture_path: str = None,
        texture_width: float = None,
        texture_height: float = None,
        flip_x: bool = False,
        flip_y: bool = False,
        solid: bool = True,
        destructible: bool = False,
        hits: int = 1,
    ):
        # Salva i parametri locali prima di chiamare super().__init__();
        # arcade.Sprite gestisce l'attributo color attraverso una property
        # che richiede l'inizializzazione della parte base.
        self.bounds = (x - width / 2, y - height, x + width / 2, y)
        self.solid = solid
        self.destructible = destructible
        self.hits = max(1, hits)
        self.damage = 0  # colpi ricevuti
        self.texture_path = texture_path
        self.texture_width = texture_width
        self.texture_height = texture_height
        self._platform_texture = None
        self._platform_color = color

        if texture_path:
            full_path = config.find_image(texture_path)
            loaded = None
            if full_path:
                try:
                    loaded = arcade.load_texture(full_path)
                except Exception as e:
                    print(f"Texture non caricata: {full_path}: {e}")
            if loaded:
                loaded = config.flip_texture(loaded, flip_x, flip_y)
            self._platform_texture = loaded

        if self._platform_texture is not None:
            super().__init__(
                path_or_texture=self._platform_texture,
                center_x=x,
                center_y=y - height / 2,
            )
            self.width = width
            self.height = height
        else:
            name = f"platform_{int(x)}_{int(y)}_{int(width)}_{int(height)}"
            fallback = arcade.Texture.create_empty(name, (1, 1), color)
            super().__init__(
                path_or_texture=fallback,
                center_x=x,
                center_y=y - height / 2,
            )
            self.width = width
            self.height = height

        # Se c'e' una texture valida, forziamo il colore a bianco opaco in modo
        # che arcade.Sprite.draw non la tinki del colore di default. Il colore
        # originale resta disponibile come _platform_color per eventuali fallback.
        if self._platform_texture is not None:
            self.color = (255, 255, 255, 255)
        else:
            self.color = self._platform_color

    @property
    def is_invisible(self):
        """True se non ha texture e il colore e' trasparente: nel gioco non si disegna."""
        return self._platform_texture is None and len(self._platform_color) == 4 and self._platform_color[3] == 0

    def take_hit(self):
        """Riceve un colpo del Capitano. True se la distrugge."""
        if not self.destructible:
            return False
        self.damage += 1
        return self.damage >= self.hits

    @property
    def is_moving(self):
        """True se un nodo della sua logica la sta spostando."""
        return self._movement is not None

    def update_position(self, delta_time):
        """Avanza lo spostamento in corso."""
        dx, dy = self.movement_step(delta_time)
        left, bottom, right, top = self.bounds
        self.bounds = left + dx, bottom + dy, right + dx, top + dy
        self.position = self.center_x + dx, self.center_y + dy

    def _shade(self, color):
        """Colore scurito in proporzione ai colpi ricevuti."""
        light = 1 - 0.6 * self.damage / self.hits
        return tuple(int(c * light) for c in color[:3]) + tuple(color[3:])

    def draw(self):
        """Disegna la piattaforma con tiling della texture se presente."""
        if self.is_invisible:
            return
        if self._platform_texture is None:
            half_w = self.width / 2
            half_h = self.height / 2
            arcade.draw_lrbt_rectangle_filled(
                self.center_x - half_w,
                self.center_x + half_w,
                self.center_y - half_h,
                self.center_y + half_h,
                self._shade(self.color),
            )
            arcade.draw_lrbt_rectangle_outline(
                self.center_x - half_w,
                self.center_x + half_w,
                self.center_y - half_h,
                self.center_y + half_h,
                arcade.color.WHITE,
                1,
            )
            return

        # Dimensioni nulle o negative bloccherebbero il ciclo di tiling
        tw = self.texture_width if (self.texture_width or 0) > 0 else self._platform_texture.width
        th = self.texture_height if (self.texture_height or 0) > 0 else self._platform_texture.height
        left = self.center_x - self.width / 2
        bottom = self.center_y - self.height / 2
        top = bottom + self.height
        right = left + self.width

        shade = arcade.types.Color(*self._shade((255, 255, 255, 255)))
        yy = bottom
        while yy < top:
            xx = left
            while xx < right:
                draw_w = min(tw, right - xx)
                draw_h = min(th, top - yy)
                arcade.draw_texture_rect(
                    self._platform_texture,
                    arcade.LBWH(xx, yy, draw_w, draw_h),
                    color=shade,
                )
                xx += tw
            yy += th

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        # Le piattaforme sono statiche
        super().update(delta_time, *args, **kwargs)
