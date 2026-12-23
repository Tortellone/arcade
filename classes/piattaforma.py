"""Piattaforma colorata/texture per il level design."""

import os

import arcade


class Piattaforma(arcade.Sprite):
    """Sprite rettangolare usato come superficie di appoggio.

    Il parametro `y` rappresenta la superficie superiore (dove si cammina).
    Lo sprite viene centrato in modo che il suo bordo superiore corrisponda a y.

    Se viene passato un percorso texture, la piattaforma viene disegnata con
    quella texture ripetuta (tiling) al posto del colore pieno.
    """

    def __init__(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        color,
        texture_path: str = None,
        texture_x: float = None,
        texture_y: float = None,
        base_dir: str = "",
    ):
        # Salva i parametri locali prima di chiamare super().__init__();
        # arcade.Sprite gestisce l'attributo color attraverso una property
        # che richiede l'inizializzazione della parte base.
        self.texture_path = texture_path
        self.texture_x = texture_x
        self.texture_y = texture_y
        self.base_dir = base_dir
        self._platform_texture = None
        self._platform_color = color

        if texture_path:
            full_path = texture_path
            if base_dir and not os.path.isabs(full_path):
                full_path = os.path.join(base_dir, full_path)

            # Se il percorso diretto non esiste, prova a cercare nella cartella
            # images o sprites (comune per le texture del progetto).
            search_paths = [full_path]
            if not os.path.isabs(texture_path):
                search_paths.extend([
                    os.path.join(base_dir, "images", texture_path),
                    os.path.join(base_dir, "sprites", texture_path),
                ])

            loaded = None
            for path in search_paths:
                try:
                    loaded = arcade.load_texture(path)
                    break
                except Exception:
                    continue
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

    def draw(self):
        """Disegna la piattaforma con tiling della texture se presente."""
        if self._platform_texture is None:
            half_w = self.width / 2
            half_h = self.height / 2
            arcade.draw_lrbt_rectangle_filled(
                self.center_x - half_w,
                self.center_x + half_w,
                self.center_y - half_h,
                self.center_y + half_h,
                self.color,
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

        tw = self.texture_x if self.texture_x is not None else self._platform_texture.width
        th = self.texture_y if self.texture_y is not None else self._platform_texture.height
        left = self.center_x - self.width / 2
        bottom = self.center_y - self.height / 2
        top = bottom + self.height
        right = left + self.width

        yy = bottom
        while yy < top:
            xx = left
            while xx < right:
                draw_w = min(tw, right - xx)
                draw_h = min(th, top - yy)
                arcade.draw_texture_rect(
                    self._platform_texture,
                    arcade.LBWH(xx, yy, draw_w, draw_h),
                )
                xx += tw
            yy += th

    def update(self, delta_time: float = 1 / 60, *args, **kwargs):
        # Le piattaforme sono statiche
        super().update(delta_time, *args, **kwargs)
